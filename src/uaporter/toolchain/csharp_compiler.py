"""Offline C# compiler bridge for Unity injected scripts and shims.

Enables instant offline validation of injected runtime shims and editor scripts
against actual Unity engine and editor assemblies without running the full
Unity editor or requiring a license.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

from ..core.models import UnityVersion


@dataclass
class CompileResult:
    """Result of an offline C# compilation."""

    success: bool
    returncode: int
    diagnostics: list[str] = field(default_factory=list)
    output_dll: Path | None = None
    raw_output: str = ""
    error_message: str = ""

    def summary(self) -> str:
        if self.success:
            return "Compilation succeeded"
        err_lines = [d for d in self.diagnostics if "error" in d.lower()]
        if err_lines:
            return "\n".join(err_lines)
        return self.error_message or self.raw_output.strip()


def compute_unity_version_defines(version: UnityVersion | str | None) -> list[str]:
    """Generate the C# scripting define symbols standard for a given Unity version."""
    if version is None:
        return ["UNITY_2018_1_OR_NEWER", "UNITY_2019_1_OR_NEWER", "UNITY_2020_1_OR_NEWER"]

    if isinstance(version, str):
        v = UnityVersion.parse(version)
    else:
        v = version

    if v is None:
        return ["UNITY_2018_1_OR_NEWER", "UNITY_2019_1_OR_NEWER", "UNITY_2020_1_OR_NEWER"]

    defines: list[str] = []
    major = v.major
    minor = v.minor
    patch = v.patch

    defines.append(f"UNITY_{major}")
    defines.append(f"UNITY_{major}_{minor}")
    defines.append(f"UNITY_{major}_{minor}_{patch}")

    milestones = [
        (5, [1, 2, 3, 4, 5, 6]),
        (2017, [1, 2, 3, 4]),
        (2018, [1, 2, 3, 4]),
        (2019, [1, 2, 3, 4]),
        (2020, [1, 2, 3]),
        (2021, [1, 2, 3]),
        (2022, [1, 2, 3]),
        (2023, [1, 2, 3]),
        (6000, [0, 1]),
    ]

    for maj, minors in milestones:
        if maj < major:
            for m in minors:
                defines.append(f"UNITY_{maj}_{m}_OR_NEWER")
        elif maj == major:
            for m in minors:
                if m <= minor:
                    defines.append(f"UNITY_{maj}_{m}_OR_NEWER")

    return defines


class UnityCSharpCompiler:
    """Compiles C# scripts against Unity Managed assemblies offline using bundled Roslyn/Mono."""

    def __init__(
        self,
        editor_path: Path,
        compiler_cmd: list[str],
        unity_version: UnityVersion | None = None,
    ):
        self.editor_path = editor_path.resolve()
        self.compiler_cmd = compiler_cmd
        self.unity_version = unity_version
        self.data_dir = self._find_data_dir(self.editor_path)

    @staticmethod
    def _find_data_dir(editor_path: Path) -> Path:
        parent = editor_path.parent
        if (parent / "Data").is_dir():
            return parent / "Data"
        if (parent.parent / "Data").is_dir():
            return parent.parent / "Data"
        return parent

    @classmethod
    def from_editor_path(cls, editor_path: Path) -> UnityCSharpCompiler | None:
        """Create a compiler instance from an installed Unity Editor binary."""
        editor_path = editor_path.resolve()
        if not editor_path.is_file():
            return None

        # Parse version from path or parent folder
        version = None
        for part in reversed(editor_path.parts):
            v = UnityVersion.parse(part)
            if v:
                version = v
                break

        data_dir = cls._find_data_dir(editor_path)
        cmd = cls._locate_compiler_cmd(data_dir)
        if not cmd:
            return None

        return cls(editor_path, cmd, version)

    @classmethod
    def discover_installed(cls) -> list[UnityCSharpCompiler]:
        """Discover compilers for all locally installed Unity editors."""
        from .hub_bridge import UnityHubBridge

        compilers: list[UnityCSharpCompiler] = []
        seen_paths: set[Path] = set()

        for _ver_str, editor_bin in UnityHubBridge.get_installed_editors():
            editor_bin = editor_bin.resolve()
            if editor_bin in seen_paths:
                continue
            seen_paths.add(editor_bin)
            comp = cls.from_editor_path(editor_bin)
            if comp:
                compilers.append(comp)

        return compilers

    @classmethod
    def _locate_compiler_cmd(cls, data_dir: Path) -> list[str] | None:
        """Find executable compiler command (mono + csc.exe, dotnet + csc.dll, or csc)."""
        import platform

        is_win = platform.system() == "Windows"
        mono_names = ("mono.exe", "mono") if is_win else ("mono",)
        dotnet_names = ("dotnet.exe", "dotnet") if is_win else ("dotnet",)

        # 1. MonoBleedingEdge mono + Roslyn csc.exe (most reliable, no libssl dependency)
        for mono_name in mono_names:
            mono_bin = data_dir / "MonoBleedingEdge" / "bin" / mono_name
            if mono_bin.is_file():
                csc_candidates = list(data_dir.glob("MonoBleedingEdge/**/Roslyn/csc.exe"))
                if not csc_candidates:
                    csc_candidates = list(data_dir.glob("MonoBleedingEdge/**/csc.exe"))
                if csc_candidates:
                    return [str(mono_bin), str(csc_candidates[0])]

        # 2. NetCore or DotNetSdk dotnet + csc.dll
        dotnets = []
        for dn_name in dotnet_names:
            dotnets.extend(data_dir.glob(f"NetCore/**/{dn_name}"))
            dotnets.extend(data_dir.glob(f"DotNetSdk/**/{dn_name}"))
        csc_dlls = list(data_dir.glob("**/Roslyn/**/csc.dll"))
        if dotnets and csc_dlls:
            return [str(dotnets[0]), str(csc_dlls[0])]

        # 3. Native Roslyn csc executable
        for csc_name in (("csc.exe", "csc") if is_win else ("csc",)):
            csc_bin = data_dir / "Tools" / "Roslyn" / csc_name
            if csc_bin.is_file():
                return [str(csc_bin)]

        # 4. Fallback to system csc or dotnet if available
        sys_csc = shutil.which("csc")
        if sys_csc:
            return [sys_csc]

        return None

    def get_reference_assemblies(self, include_editor: bool = False) -> list[Path]:
        """Collect all relevant engine, editor, and UI assemblies."""
        refs: list[Path] = []
        managed_dir = self.data_dir / "Managed"
        if managed_dir.is_dir():
            for dll in managed_dir.glob("*.dll"):
                refs.append(dll)
            engine_dir = managed_dir / "UnityEngine"
            if engine_dir.is_dir():
                for dll in engine_dir.glob("*.dll"):
                    refs.append(dll)

        # Search for UnityEngine.UI.dll (uGUI) across package templates / extensions
        ugui_candidates = list(self.data_dir.glob("Resources/PackageManager/**/UnityEngine.UI.dll"))
        if not ugui_candidates:
            ugui_candidates = list(self.data_dir.glob("UnityExtensions/**/UnityEngine.UI.dll"))
        if ugui_candidates:
            refs.append(ugui_candidates[0])

        # Unity 2021.2+ (including 2022/2023/Unity 6) reference netstandard 2.1 from NetStandard/ref/
        if not any(r.name.lower() == "netstandard.dll" for r in refs):
            ns_ref = self.data_dir / "NetStandard" / "ref" / "2.1.0" / "netstandard.dll"
            if ns_ref.is_file():
                refs.append(ns_ref)
                shims_netfx = self.data_dir / "NetStandard" / "compat" / "2.1.0" / "shims" / "netfx"
                if shims_netfx.is_dir():
                    refs.extend(sorted(shims_netfx.glob("*.dll")))
                shims_ns = self.data_dir / "NetStandard" / "compat" / "2.1.0" / "shims" / "netstandard"
                if shims_ns.is_dir():
                    refs.extend(sorted(shims_ns.glob("*.dll")))
            else:
                for ns_rel in (
                    "NetStandard/ref/2.0.0/netstandard.dll",
                    "MonoBleedingEdge/lib/mono/4.8-api/Facades/netstandard.dll",
                    "MonoBleedingEdge/lib/mono/4.7.1-api/Facades/netstandard.dll",
                ):
                    ns_cand = self.data_dir / ns_rel
                    if ns_cand.is_file():
                        refs.append(ns_cand)
                        break

        return refs

    def compile(
        self,
        source_files: Sequence[Path],
        output_dll: Path,
        is_editor: bool = False,
        is_android: bool = False,
        extra_defines: Sequence[str] | None = None,
        extra_references: Sequence[Path] | None = None,
    ) -> CompileResult:
        """Compile a list of C# source files into an assembly DLL."""
        valid_sources = [s.resolve() for s in source_files if s.is_file()]
        if not valid_sources:
            return CompileResult(success=True, returncode=0, diagnostics=[], output_dll=output_dll)

        output_dll.parent.mkdir(parents=True, exist_ok=True)

        defines = compute_unity_version_defines(self.unity_version)
        if is_android:
            defines.append("UNITY_ANDROID")
        else:
            import platform
            standalone_sym = "UNITY_STANDALONE_WIN" if platform.system() == "Windows" else "UNITY_STANDALONE_LINUX"
            defines.extend(["UNITY_STANDALONE", standalone_sym, "UNITY_64"])

        if is_editor:
            defines.append("UNITY_EDITOR")

        if extra_defines:
            defines.extend(extra_defines)

        # Build reference list
        ref_files = self.get_reference_assemblies(include_editor=is_editor)
        if extra_references:
            ref_files.extend(extra_references)

        # Use a response file (@args.rsp) so large reference lists (e.g. Unity 6 +
        # NetStandard 2.1 shims) never hit the Windows 32 KB CreateProcess limit.
        rsp_lines = [
            "-target:library",
            f'-out:"{str(output_dll)}"',
            f"-define:{';'.join(defines)}",
            "-nowarn:CS0162,CS0219",
            *(f'-r:"{str(r)}"' for r in ref_files if r.is_file()),
            *(f'"{str(s)}"' for s in valid_sources),
        ]
        rsp_path = output_dll.with_suffix(output_dll.suffix + ".rsp")
        rsp_path.write_text("\n".join(rsp_lines) + "\n", encoding="utf-8")

        cmd = [*self.compiler_cmd, f"@{str(rsp_path)}"]

        env = os.environ.copy()
        env["DOTNET_SYSTEM_GLOBALIZATION_INVARIANT"] = "1"

        try:
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                env=env,
                timeout=30,
            )
        except Exception as exc:
            return CompileResult(
                success=False,
                returncode=-1,
                diagnostics=[str(exc)],
                output_dll=output_dll,
                raw_output="",
                error_message=f"Failed to run C# compiler: {exc}",
            )
        finally:
            try:
                rsp_path.unlink(missing_ok=True)
            except OSError:
                pass

        raw = res.stdout + ("\n" + res.stderr if res.stderr else "")
        diagnostics = [line.strip() for line in raw.splitlines() if line.strip()]

        return CompileResult(
            success=(res.returncode == 0 and output_dll.is_file()),
            returncode=res.returncode,
            diagnostics=diagnostics,
            output_dll=output_dll if res.returncode == 0 else None,
            raw_output=raw,
            error_message="" if res.returncode == 0 else "\n".join(diagnostics),
        )

    def compile_project_injected_scripts(
        self,
        project_path: Path,
        is_android: bool = False,
        output_dir: Path | None = None,
        only_injected: bool = True,
    ) -> tuple[CompileResult, CompileResult | None]:
        """Compile all injected runtime and editor scripts for a project."""
        project_path = project_path.resolve()
        assets_dir = project_path / "Assets"
        if not assets_dir.is_dir():
            return CompileResult(
                success=False,
                returncode=-1,
                diagnostics=["Assets directory not found"],
                raw_output="Assets directory not found",
            ), None

        if output_dir is None:
            output_dir = project_path / "Temp" / "UAPorterCompileCheck"
        output_dir.mkdir(parents=True, exist_ok=True)

        all_cs = sorted(list(assets_dir.rglob("*.cs")))
        if only_injected:
            all_cs = [
                f for f in all_cs
                if "uaporter" in f.name.lower() or f.name in ("PortBuilder.cs", "TouchManager.cs")
            ]

        editor_cs = [f for f in all_cs if "Editor" in f.parts]
        runtime_cs = [f for f in all_cs if "Editor" not in f.parts]

        # 1. Compile runtime scripts
        runtime_dll = output_dir / "UAPorterRuntime.dll"
        rt_res = self.compile(
            runtime_cs,
            runtime_dll,
            is_editor=False,
            is_android=is_android,
        )
        if not rt_res.success:
            return rt_res, None

        # 2. Compile editor scripts referencing runtime
        ed_res = None
        if editor_cs:
            editor_dll = output_dir / "UAPorterEditor.dll"
            extra_refs = [runtime_dll] if runtime_dll.is_file() else []
            ed_res = self.compile(
                editor_cs,
                editor_dll,
                is_editor=True,
                is_android=is_android,
                extra_references=extra_refs,
            )

        return rt_res, ed_res
