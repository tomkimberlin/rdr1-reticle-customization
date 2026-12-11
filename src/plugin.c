#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>
#include "settings.h"

// The names below are the published x64 RedHook v0.8 SDK imports.
#define IMPORT __declspec(dllimport)
IMPORT void InitNative(uint32_t) __asm__("?NativeInit@@YAXI@Z");
IMPORT void PushNative(uint64_t) __asm__("?NativePush64@@YAX_K@Z");
IMPORT uint64_t *CallNative(void) __asm__("?NativeCall@@YAPEA_KXZ");
IMPORT void WaitScript(uint64_t) __asm__("?ScriptWait@@YAX_K@Z");
IMPORT void RegisterScript(HMODULE,
                           void (*)(void)) __asm__("?ScriptRegister@@YAXPEAUHINSTANCE__@@P6AXXZ@Z");
IMPORT void UnregisterScript(HMODULE) __asm__("?ScriptUnregister@@YAXPEAUHINSTANCE__@@@Z");
enum {
    MOVIE_LOADED = 0x9d20bdc4,
    SET_FLOAT = 0xdf024c94,
    SET_INT = 0x4778a580,
    IS_PAUSED = 0x57246c02
};
static uint64_t call(uint32_t id, const uint64_t *args, int count) {
    InitNative(id);
    for (int i = 0; i < count; i++)
        PushNative(args[i]);
    uint64_t *result = CallNative();
    return result ? *result : 0;
}
#define PTR(x) ((uint64_t)(uintptr_t)(x))
static int loaded(const char *name) {
    return (call(MOVIE_LOADED, (uint64_t[]){PTR(name)}, 1) & 255) != 0;
}
static int setint(const char *movie, const char *key, int value) {
    return (int)call(SET_INT, (uint64_t[]){PTR(movie), PTR(key), (uint32_t)value}, 3);
}
static wchar_t config[MAX_PATH], tempConfig[MAX_PATH];
static int registered;
static wchar_t qaPath[MAX_PATH];
static int tracing;
static void note(const char *event, int x, int y) {
    if (!tracing)
        return;
    HANDLE file =
        CreateFileW(qaPath, FILE_APPEND_DATA, FILE_SHARE_READ, NULL, OPEN_ALWAYS, 0, NULL);
    if (file == INVALID_HANDLE_VALUE)
        return;
    char line[120];
    int n = snprintf(line, sizeof(line), "%llu %s %d %d\r\n", (unsigned long long)GetTickCount64(),
                     event, x, y);
    DWORD wrote = 0;
    WriteFile(file, line, n, &wrote, NULL);
    CloseHandle(file);
}
static HMODULE self;

static int init_paths(void) {
    wchar_t base[MAX_PATH], path[MAX_PATH];
    DWORD n = GetModuleFileNameW(self, base, MAX_PATH);
    if (!n || n >= MAX_PATH - 65)
        return 0;
    wchar_t *slash = wcsrchr(base, L'\\');
    if (!slash)
        return 0;
    *slash = 0;
    swprintf(path, MAX_PATH, L"%ls\\ReticleSettings", base);
    DWORD attributes = GetFileAttributesW(path);
    if (attributes == INVALID_FILE_ATTRIBUTES || !(attributes & FILE_ATTRIBUTE_DIRECTORY) ||
        (attributes & FILE_ATTRIBUTE_REPARSE_POINT))
        return 0;
    swprintf(path, MAX_PATH, L"%ls\\ReticleSettings\\qa.flag", base);
    tracing = GetFileAttributesW(path) != INVALID_FILE_ATTRIBUTES;
    swprintf(qaPath, MAX_PATH, L"%ls\\ReticleSettings\\qa.log", base);
    swprintf(config, MAX_PATH, L"%ls\\ReticleSettings\\settings.ini", base);
    swprintf(tempConfig, MAX_PATH, L"%ls\\ReticleSettings\\settings.tmp0", base);
    return 1;
}
#include "prefs.h"
static int publish_hud(Settings s) {
    int x = setint("mp_HUD", "Reticle.rrSize", s.size);
    int y = setint("mp_HUD", "Reticle.rrOpacity", s.opacity);
    int mode =
        x && y &&
        setint("mp_HUD", "Reticle.rrMode", (s.size == 100 && s.opacity == 100) ? 17392 : 17391);
    note("publish", x && y, mode);
    note("values", s.size, s.opacity);
    return mode;
}
#include "bridge.h"
static int supported_host(void) {
    wchar_t path[MAX_PATH];
    DWORD n = GetModuleFileNameW(NULL, path, MAX_PATH);
    if (!n || n >= MAX_PATH)
        return 0;
    wchar_t *base = wcsrchr(path, L'\\');
    if (!base || _wcsicmp(base + 1, L"RDR.exe"))
        return 0;
    HANDLE f = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_DELETE, NULL,
                           OPEN_EXISTING, 0, NULL);
    if (f == INVALID_HANDLE_VALUE)
        return 0;
    unsigned char h[1024];
    DWORD read = 0;
    BOOL ok = ReadFile(f, h, sizeof(h), &read, NULL);
    CloseHandle(f);
    if (!ok || read != sizeof(h))
        return 0;
    uint32_t pe, stamp, sz;
    memcpy(&pe, h + 60, 4);
    if (pe != 0x170 || memcmp(h + pe, "PE\0\0\x64\x86", 6))
        return 0;
    memcpy(&stamp, h + pe + 8, 4);
    memcpy(&sz, h + pe + 24 + 56, 4);
    return stamp == 0x673783f3 && sz == 0x5a5ec600;
}
BOOL WINAPI DllMain(HINSTANCE module, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH && supported_host()) {
        // The game retains native callback addresses for the process lifetime.
        HMODULE keep = NULL;
        if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS |
                                    GET_MODULE_HANDLE_EX_FLAG_PIN,
                                (LPCWSTR)&script, &keep))
            return TRUE;
        self = module;
        DisableThreadLibraryCalls(module);
        RegisterScript(module, script);
        registered = 1;
        QueueUserWorkItem(prepare_title, NULL, WT_EXECUTEDEFAULT);
    } else if (reason == DLL_PROCESS_DETACH && registered)
        UnregisterScript(module);
    return TRUE;
}
