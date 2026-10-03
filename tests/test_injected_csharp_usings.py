"""Guard: every C# file UAPorter injects must resolve the BCL types it uses.

Injected scripts compile inside arbitrary decompiled games, so a missing
``using`` directive breaks *every* port (e.g. CS0246 'List<>' not found).
Each type below must either be fully qualified or have its namespace imported.
"""

import re
from pathlib import Path

from uaporter.android.injector import inject_android_assets
from uaporter.android.project_patcher import (
    enhance_build_reliability,
    inject_runtime_compatibility_shims,
    unify_unity_defines_and_api_level,
)

# Unqualified type token -> namespace that must be imported to use it.
REQUIRED_NAMESPACES = {
    r"\bList<": "System.Collections.Generic",
    r"\bDictionary<": "System.Collections.Generic",
    r"\bHashSet<": "System.Collections.Generic",
    r"\bQueue<": "System.Collections.Generic",
    r"\bStack<": "System.Collections.Generic",
    r"\bIEnumerable<": "System.Collections.Generic",
    r"\bIList\b": "System.Collections",
    r"\bIEnumerator\b": "System.Collections",
    r"\bFieldInfo\b": "System.Reflection",
    r"\bBindingFlags\b": "System.Reflection",
    r"\bMethodInfo\b": "System.Reflection",
    r"\bPropertyInfo\b": "System.Reflection",
    r"\.(?:Where|Select|Any|FirstOrDefault|OrderBy)\(": "System.Linq",
    r"\bFile\.": "System.IO",
    r"\bDirectory\.": "System.IO",
}


def _strip_noise(code: str) -> str:
    code = re.sub(r"//[^\n]*", "", code)
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.DOTALL)
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', code)


def _missing_usings(code: str) -> list[str]:
    usings = set(re.findall(r"^\s*using\s+([\w.]+)\s*;", code, re.MULTILINE))
    body = _strip_noise(code)
    problems = []
    for pattern, ns in REQUIRED_NAMESPACES.items():
        for m in re.finditer(pattern, body):
            # Fully qualified usage (e.g. System.Collections.Generic.List<) is fine.
            if body[max(0, m.start() - len(ns) - 1):m.start()].endswith(ns + "."):
                continue
            if ns not in usings:
                problems.append(f"{m.group(0)!r} needs 'using {ns};'")
                break
    return problems


def test_all_injected_csharp_resolves_bcl_types(tmp_path: Path):
    proj = tmp_path / "project"
    (proj / "Assets").mkdir(parents=True)
    (proj / "ProjectSettings").mkdir()

    inject_runtime_compatibility_shims(proj)
    enhance_build_reliability(proj)
    unify_unity_defines_and_api_level(proj)
    inject_android_assets(proj, is_android=False)
    inject_android_assets(proj, is_android=True)

    cs_files = list((proj / "Assets").rglob("*.cs"))
    assert cs_files, "expected injected C# scripts"

    failures = {
        str(f.relative_to(proj)): issues
        for f in cs_files
        if (issues := _missing_usings(f.read_text(encoding="utf-8")))
    }
    assert not failures, f"Injected C# with unresolved types: {failures}"
