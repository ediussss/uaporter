/* Universal FMOD & Studio Linux stub library for UAPorter */
#include <stddef.h>
#include <stdint.h>

static char dummy_handle[4096] = {0};

int FMOD5_Memory_GetStats(int* currentalloced, int* maxalloced, int blocking) {
    if (currentalloced) *currentalloced = 1024 * 1024;
    if (maxalloced) *maxalloced = 2048 * 1024;
    return 0;
}

int FMOD_Studio_System_Create(void** system, unsigned int headerversion) {
    if (system) *system = (void*)dummy_handle;
    return 0;
}

int FMOD_Studio_System_GetCoreSystem(void* system, void** core) {
    if (core) *core = (void*)dummy_handle;
    return 0;
}

int FMOD_Studio_System_GetBus(void* system, const char* path, void** bus) {
    if (bus) *bus = (void*)dummy_handle;
    return 0;
}

int FMOD_Studio_Bus_GetChannelGroup(void* bus, void** cg) {
    if (cg) *cg = (void*)dummy_handle;
    return 0;
}

int FMOD_Studio_System_GetEvent(void* system, const char* path, void** desc) {
    if (desc) *desc = (void*)dummy_handle;
    return 0;
}

int FMOD_Studio_System_GetEventByID(void* system, const void* id, void** desc) {
    if (desc) *desc = (void*)dummy_handle;
    return 0;
}

int FMOD_Studio_EventDescription_CreateInstance(void* desc, void** instance) {
    if (instance) *instance = (void*)dummy_handle;
    return 0;
}

int FMOD_Studio_System_LoadBankFile(void* system, const char* name, unsigned int flags, void** bank) {
    if (bank) *bank = (void*)dummy_handle;
    return 0;
}

int FMOD_Studio_System_LoadBankMemory(void* system, const void* buf, int len, int m, unsigned int f, void** bank) {
    if (bank) *bank = (void*)dummy_handle;
    return 0;
}

int FMOD_Studio_Bank_GetLoadingState(void* bank, int* state) {
    if (state) *state = 2;
    return 0;
}

int FMOD_Studio_Bank_GetSampleLoadingState(void* bank, int* state) {
    if (state) *state = 2;
    return 0;
}

int FMOD_Studio_EventInstance_GetPlaybackState(void* instance, int* state) {
    if (state) *state = 1;
    return 0;
}

int FMOD_Studio_EventDescription_IsValid(void* desc) { return 1; }

int FMOD_Studio_EventInstance_IsValid(void* instance) { return 1; }

int FMOD_Studio_System_IsValid(void* system) { return 1; }

int FMOD_Studio_Bank_IsValid(void* bank) { return 1; }

int FMOD_Studio_EventDescription_Is3D(void* desc, int* is3d) {
    if (is3d) *is3d = 0;
    return 0;
}

int FMOD_Studio_EventDescription_IsOneshot(void* desc, int* oneshot) {
    if (oneshot) *oneshot = 1;
    return 0;
}

int FMOD_Studio_EventDescription_GetLength(void* desc, int* len) {
    if (len) *len = 1000;
    return 0;
}

int FMOD_Studio_EventInstance_GetDescription(void* inst, void** desc) {
    if (desc) *desc = (void*)dummy_handle;
    return 0;
}

int FMOD_Studio_System_GetVCA(void* system, const char* path, void** vca) {
    if (vca) *vca = (void*)dummy_handle;
    return 0;
}

void* FMODGetPluginDescriptionList(void) { return 0; }

void* FMOD_ResonanceAudioListener_GetDSPDescription(void) { return 0; }

void* FMOD_ResonanceAudioSoundfield_GetDSPDescription(void) { return 0; }

void* FMOD_ResonanceAudioSource_GetDSPDescription(void) { return 0; }

int FMOD5_ChannelGroup_AddDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_AddFadePoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_AddGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Get3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Get3DConeOrientation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Get3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Get3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Get3DDistanceFilter(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Get3DDopplerLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Get3DLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Get3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Get3DOcclusion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Get3DSpread(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetAudibility(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetChannel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetDSPClock(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetDSPIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetDelay(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetFadePoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetLowPassGain(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetMute(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetNumChannels(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetNumDSPs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetNumGroups(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetParentGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetPitch(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetSystemObject(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_GetVolumeRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_IsPlaying(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_RemoveDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_RemoveFadePoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Set3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Set3DConeOrientation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Set3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Set3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Set3DDistanceFilter(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Set3DDopplerLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Set3DLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Set3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Set3DOcclusion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Set3DSpread(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetDSPIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetDelay(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetFadePointRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetLowPassGain(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetMixLevelsInput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetMixLevelsOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetMute(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetPan(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetPitch(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_SetVolumeRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_ChannelGroup_Stop(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_AddDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_AddFadePoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Get3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Get3DConeOrientation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Get3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Get3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Get3DDistanceFilter(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Get3DDopplerLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Get3DLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Get3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Get3DOcclusion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Get3DSpread(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetAudibility(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetCurrentSound(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetDSPClock(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetDSPIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetDelay(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetFadePoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetFrequency(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetLoopCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetLoopPoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetLowPassGain(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetMute(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetNumDSPs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetPitch(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetPriority(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetSystemObject(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_GetVolumeRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_IsPlaying(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_IsVirtual(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_RemoveDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_RemoveFadePoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Set3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Set3DConeOrientation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Set3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Set3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Set3DDistanceFilter(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Set3DDopplerLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Set3DLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Set3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Set3DOcclusion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Set3DSpread(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetDSPIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetDelay(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetFadePointRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetFrequency(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetLoopCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetLoopPoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetLowPassGain(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetMixLevelsInput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetMixLevelsOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetMute(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetPan(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetPitch(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetPriority(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_SetVolumeRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Channel_Stop(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSPConnection_GetInput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSPConnection_GetMix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSPConnection_GetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSPConnection_GetOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSPConnection_GetType(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSPConnection_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSPConnection_SetMix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSPConnection_SetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSPConnection_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_AddInput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_DisconnectAll(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_DisconnectFrom(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetBypass(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetCPUUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetChannelFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetDataParameterIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetIdle(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetInput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetMeteringEnabled(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetMeteringInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetNumInputs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetNumOutputs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetNumParameters(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetOutputChannelFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetParameterBool(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetParameterData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetParameterFloat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetParameterInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetParameterInt(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetSystemObject(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetType(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_GetWetDryMix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_Reset(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetBypass(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetChannelFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetMeteringEnabled(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetParameterBool(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetParameterData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetParameterFloat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetParameterInt(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_SetWetDryMix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_DSP_ShowConfigDialog(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Debug_Initialize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_File_GetDiskBusy(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_File_SetDiskBusy(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_AddPolygon(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_GetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_GetMaxPolygons(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_GetNumPolygons(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_GetPolygonAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_GetPolygonNumVertices(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_GetPolygonVertex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_GetPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_GetRotation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_GetScale(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_Save(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_SetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_SetPolygonAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_SetPolygonVertex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_SetPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_SetRotation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_SetScale(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Geometry_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Memory_Initialize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Reverb3D_Get3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Reverb3D_GetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Reverb3D_GetProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Reverb3D_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Reverb3D_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Reverb3D_Set3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Reverb3D_SetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Reverb3D_SetProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Reverb3D_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_GetMaxAudible(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_GetMaxAudibleBehavior(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_GetMuteFadeSpeed(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_GetName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_GetNumPlaying(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_GetNumSounds(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_GetSound(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_GetSystemObject(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_GetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_SetMaxAudible(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_SetMaxAudibleBehavior(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_SetMuteFadeSpeed(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_SetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_SoundGroup_Stop(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_AddSyncPoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_DeleteSyncPoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_Get3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_Get3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_Get3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetDefaults(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetLength(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetLoopCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetLoopPoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetMusicChannelVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetMusicNumChannels(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetMusicSpeed(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetNumSubSounds(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetNumSyncPoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetNumTags(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetOpenState(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetSoundGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetSubSound(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetSubSoundParent(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetSyncPoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetSyncPointInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetSystemObject(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetTag(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_Lock(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_ReadData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_SeekData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_Set3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_Set3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_Set3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_SetDefaults(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_SetLoopCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_SetLoopPoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_SetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_SetMusicChannelVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_SetMusicSpeed(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_SetSoundGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Sound_Unlock(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_AttachChannelGroupToPort(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_AttachFileSystem(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Close(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Create(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_CreateChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_CreateDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_CreateDSPByPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_CreateDSPByType(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_CreateGeometry(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_CreateReverb3D(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_CreateSound(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_CreateSoundGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_CreateStream(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_DetachChannelGroupFromPort(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Get3DListenerAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Get3DNumListeners(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Get3DSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetAdvancedSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetCPUUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetChannel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetChannelsPlaying(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetDSPBufferSize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetDSPInfoByPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetDSPInfoByType(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetDefaultMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetDriver(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetDriverInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetFileUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetGeometryOcclusion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetGeometrySettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetMasterChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetMasterSoundGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetNestedPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetNetworkProxy(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetNetworkTimeout(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetNumDrivers(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetNumNestedPlugins(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetNumPlugins(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetOutputByPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetOutputHandle(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetPluginHandle(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetPluginInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetRecordDriverInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetRecordNumDrivers(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetRecordPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetSoftwareChannels(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetSoftwareFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetSpeakerModeChannels(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetSpeakerPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetStreamBufferSize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_GetVersion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Init(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_IsRecording(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_LoadGeometry(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_LoadPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_LockDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_MixerResume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_MixerSuspend(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_PlayDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_PlaySound(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_RecordStart(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_RecordStop(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_RegisterCodec(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_RegisterDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_RegisterOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Set3DListenerAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Set3DNumListeners(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Set3DRolloffCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Set3DSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetAdvancedSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetDSPBufferSize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetDriver(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetFileSystem(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetGeometrySettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetNetworkProxy(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetNetworkTimeout(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetOutputByPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetPluginPath(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetSoftwareChannels(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetSoftwareFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetSpeakerPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetStreamBufferSize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_UnloadPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_UnlockDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_System_Update(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD5_Thread_SetAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_AddDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_AddFadePoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_AddGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Get3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Get3DConeOrientation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Get3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Get3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Get3DDistanceFilter(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Get3DDopplerLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Get3DLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Get3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Get3DOcclusion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Get3DSpread(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetAudibility(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetChannel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetDSPClock(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetDSPIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetDelay(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetFadePoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetLowPassGain(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetMute(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetNumChannels(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetNumDSPs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetNumGroups(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetParentGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetPitch(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetSystemObject(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_GetVolumeRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_IsPlaying(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_RemoveDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_RemoveFadePoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Set3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Set3DConeOrientation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Set3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Set3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Set3DDistanceFilter(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Set3DDopplerLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Set3DLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Set3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Set3DOcclusion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Set3DSpread(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetDSPIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetDelay(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetFadePointRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetLowPassGain(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetMixLevelsInput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetMixLevelsOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetMute(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetPan(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetPitch(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_SetVolumeRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_ChannelGroup_Stop(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_AddDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_AddFadePoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Get3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Get3DConeOrientation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Get3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Get3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Get3DDistanceFilter(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Get3DDopplerLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Get3DLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Get3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Get3DOcclusion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Get3DSpread(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetAudibility(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetCurrentSound(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetDSPClock(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetDSPIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetDelay(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetFadePoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetFrequency(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetLoopCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetLoopPoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetLowPassGain(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetMute(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetNumDSPs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetPitch(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetPriority(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetSystemObject(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_GetVolumeRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_IsPlaying(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_IsVirtual(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_RemoveDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_RemoveFadePoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Set3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Set3DConeOrientation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Set3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Set3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Set3DDistanceFilter(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Set3DDopplerLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Set3DLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Set3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Set3DOcclusion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Set3DSpread(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetDSPIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetDelay(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetFadePointRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetFrequency(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetLoopCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetLoopPoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetLowPassGain(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetMixLevelsInput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetMixLevelsOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetMute(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetPan(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetPitch(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetPriority(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_SetVolumeRamp(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Channel_Stop(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSPConnection_GetInput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSPConnection_GetMix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSPConnection_GetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSPConnection_GetOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSPConnection_GetType(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSPConnection_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSPConnection_SetMix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSPConnection_SetMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSPConnection_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_AddInput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_DisconnectAll(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_DisconnectFrom(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetBypass(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetCPUUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetChannelFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetDataParameterIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetIdle(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetInput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetMeteringEnabled(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetMeteringInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetNumInputs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetNumOutputs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetNumParameters(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetOutputChannelFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetParameterBool(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetParameterData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetParameterFloat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetParameterInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetParameterInt(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetSystemObject(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetType(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_GetWetDryMix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_Reset(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetBypass(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetChannelFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetMeteringEnabled(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetParameterBool(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetParameterData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetParameterFloat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetParameterInt(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_SetWetDryMix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_DSP_ShowConfigDialog(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Debug_Initialize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_File_GetDiskBusy(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_File_SetDiskBusy(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_AddPolygon(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_GetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_GetMaxPolygons(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_GetNumPolygons(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_GetPolygonAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_GetPolygonNumVertices(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_GetPolygonVertex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_GetPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_GetRotation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_GetScale(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_Save(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_SetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_SetPolygonAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_SetPolygonVertex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_SetPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_SetRotation(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_SetScale(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Geometry_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Memory_GetStats(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Memory_Initialize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_CriticalSection_Create(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_CriticalSection_Enter(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_CriticalSection_Free(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_CriticalSection_IsLocked(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_CriticalSection_Leave(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_CriticalSection_TryEnter(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_Debug_Output(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_File_Close(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_File_Open(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_File_Read(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_File_Seek(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_File_Write(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_Thread_Create(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_Thread_Destroy(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_Time_GetUs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_OS_Time_Sleep(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Reverb3D_Get3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Reverb3D_GetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Reverb3D_GetProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Reverb3D_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Reverb3D_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Reverb3D_Set3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Reverb3D_SetActive(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Reverb3D_SetProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Reverb3D_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_GetMaxAudible(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_GetMaxAudibleBehavior(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_GetMuteFadeSpeed(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_GetName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_GetNumPlaying(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_GetNumSounds(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_GetSound(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_GetSystemObject(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_GetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_SetMaxAudible(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_SetMaxAudibleBehavior(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_SetMuteFadeSpeed(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_SetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_SoundGroup_Stop(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_AddSyncPoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_DeleteSyncPoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_Get3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_Get3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_Get3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetDefaults(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetLength(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetLoopCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetLoopPoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetMusicChannelVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetMusicNumChannels(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetMusicSpeed(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetNumSubSounds(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetNumSyncPoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetNumTags(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetOpenState(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetSoundGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetSubSound(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetSubSoundParent(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetSyncPoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetSyncPointInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetSystemObject(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetTag(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_Lock(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_ReadData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_SeekData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_Set3DConeSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_Set3DCustomRolloff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_Set3DMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_SetDefaults(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_SetLoopCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_SetLoopPoints(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_SetMode(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_SetMusicChannelVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_SetMusicSpeed(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_SetSoundGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Sound_Unlock(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetBusCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetBusList(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetEventCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetEventList(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetPath(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetStringCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetStringInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetVCACount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_GetVCAList(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_LoadSampleData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_Unload(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bank_UnloadSampleData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_GetCPUUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_GetID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_GetMemoryUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_GetMute(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_GetPath(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_GetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_GetPortIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_GetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_IsValid(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_LockChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_SetMute(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_SetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_SetPortIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_SetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_StopAllEvents(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_Bus_UnlockChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_GetCommandAtTime(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_GetCommandCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_GetCommandInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_GetCommandString(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_GetCurrentCommand(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_GetLength(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_GetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_GetPlaybackState(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_GetSystem(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_IsValid(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_SeekToCommand(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_SeekToTime(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_SetBankPath(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_SetCreateInstanceCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_SetFrameCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_SetLoadBankCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_SetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_Start(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_CommandReplay_Stop(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetInstanceCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetInstanceList(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetParameterDescriptionByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetParameterDescriptionByIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetParameterDescriptionByName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetParameterDescriptionCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetParameterLabelByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetParameterLabelByIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetParameterLabelByName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetPath(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetSampleLoadingState(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetSoundSize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetUserProperty(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetUserPropertyByIndex(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_GetUserPropertyCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_HasSustainPoint(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_IsDopplerEnabled(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_IsSnapshot(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_IsStream(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_LoadSampleData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_ReleaseAllInstances(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventDescription_UnloadSampleData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_Get3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetCPUUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetListenerMask(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetMemoryUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetMinMaxDistance(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetParameterByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetParameterByName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetPitch(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetProperty(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetReverbLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetSystem(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetTimelinePosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_GetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_IsVirtual(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_KeyOff(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_Set3DAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetListenerMask(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetParameterByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetParameterByIDWithLabel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetParameterByName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetParameterByNameWithLabel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetParametersByIDs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetPaused(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetPitch(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetProperty(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetReverbLevel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetTimelinePosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_SetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_Start(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_EventInstance_Stop(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_ParseID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_FlushCommands(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_FlushSampleLoading(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetAdvancedSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetBank(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetBankByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetBankCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetBankList(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetBufferUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetBusByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetCPUUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetListenerAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetListenerWeight(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetMemoryUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetNumListeners(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetParameterByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetParameterByName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetParameterDescriptionByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetParameterDescriptionByName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetParameterDescriptionCount(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetParameterDescriptionList(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetParameterLabelByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetParameterLabelByName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetSoundInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_GetVCAByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_Initialize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_LoadBankCustom(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_LoadCommandReplay(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_LookupID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_LookupPath(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_RegisterPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_ResetBufferUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetAdvancedSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetListenerAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetListenerWeight(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetNumListeners(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetParameterByID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetParameterByIDWithLabel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetParameterByName(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetParameterByNameWithLabel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetParametersByIDs(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_StartCommandCapture(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_StopCommandCapture(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_UnloadAll(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_UnregisterPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_System_Update(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_VCA_GetID(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_VCA_GetPath(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_VCA_GetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_VCA_IsValid(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Studio_VCA_SetVolume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_AttachChannelGroupToPort(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_AttachFileSystem(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Close(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Create(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_CreateChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_CreateDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_CreateDSPByPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_CreateDSPByType(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_CreateGeometry(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_CreateReverb3D(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_CreateSound(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_CreateSoundGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_CreateStream(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_DetachChannelGroupFromPort(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Get3DListenerAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Get3DNumListeners(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Get3DSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetAdvancedSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetCPUUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetChannel(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetChannelsPlaying(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetDSPBufferSize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetDSPInfoByPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetDSPInfoByType(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetDefaultMixMatrix(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetDriver(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetDriverInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetFileUsage(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetGeometryOcclusion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetGeometrySettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetMasterChannelGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetMasterSoundGroup(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetNestedPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetNetworkProxy(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetNetworkTimeout(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetNumDrivers(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetNumNestedPlugins(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetNumPlugins(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetOutputByPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetOutputHandle(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetPluginHandle(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetPluginInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetRecordDriverInfo(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetRecordNumDrivers(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetRecordPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetSoftwareChannels(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetSoftwareFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetSpeakerModeChannels(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetSpeakerPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetStreamBufferSize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_GetVersion(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Init(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_IsRecording(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_LoadGeometry(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_LoadPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_LockDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_MixerResume(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_MixerSuspend(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_PlayDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_PlaySound(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_RecordStart(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_RecordStop(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_RegisterCodec(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_RegisterDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_RegisterOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Release(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Set3DListenerAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Set3DNumListeners(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Set3DRolloffCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Set3DSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetAdvancedSettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetCallback(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetDSPBufferSize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetDriver(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetFileSystem(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetGeometrySettings(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetNetworkProxy(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetNetworkTimeout(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetOutput(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetOutputByPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetPluginPath(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetReverbProperties(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetSoftwareChannels(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetSoftwareFormat(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetSpeakerPosition(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetStreamBufferSize(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_SetUserData(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_UnloadPlugin(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_UnlockDSP(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_System_Update(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
int FMOD_Thread_SetAttributes(void* a, void* b, void* c, void* d, void* e, void* f) { return 0; }
