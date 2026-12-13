// Calls the Display layer's existing command registration and progress-bar
// methods on the one supported game build. No code pages or game vtables change.
#include <bcrypt.h>
static BYTE *image;
static volatile LONG values;
static void *owner;
static BOOL inSync, ready;
static Settings current(void) { return unpack(InterlockedCompareExchange(&values, 0, 0)); }

static BOOL verify_exe(void) {
    const BYTE expected[32] = {0xcc, 0x27, 0x98, 0x3d, 0x9b, 0x91, 0x83, 0xad, 0x32, 0xbf, 0x9f,
                               0x12, 0xd2, 0x34, 0xa3, 0xb7, 0x6c, 0xed, 0x27, 0xd3, 0x2c, 0xce,
                               0x05, 0x42, 0x79, 0x89, 0x5d, 0x65, 0xe7, 0x65, 0xb2, 0xc5};
    wchar_t path[MAX_PATH];
    DWORD length = GetModuleFileNameW(NULL, path, MAX_PATH);
    if (!length || length >= MAX_PATH)
        return FALSE;
    HANDLE f = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_DELETE, NULL,
                           OPEN_EXISTING, FILE_FLAG_SEQUENTIAL_SCAN, NULL);
    if (f == INVALID_HANDLE_VALUE)
        return FALSE;
    BCRYPT_ALG_HANDLE alg = NULL;
    BCRYPT_HASH_HANDLE hash = NULL;
    BYTE digest[32], block[32768];
    BOOL ok = BCryptOpenAlgorithmProvider(&alg, BCRYPT_SHA256_ALGORITHM, NULL, 0) == 0 &&
              BCryptCreateHash(alg, &hash, NULL, 0, NULL, 0, 0) == 0;
    DWORD n = 0;
    while (ok) {
        ok = ReadFile(f, block, sizeof(block), &n, NULL);
        if (!ok || !n)
            break;
        ok = BCryptHashData(hash, block, n, 0) == 0;
    }
    ok = ok && BCryptFinishHash(hash, digest, sizeof(digest), 0) == 0 &&
         !memcmp(digest, expected, sizeof(digest));
    if (hash)
        BCryptDestroyHash(hash);
    if (alg)
        BCryptCloseAlgorithmProvider(alg, 0);
    CloseHandle(f);
    return ok;
}

typedef void *(*Lookup)(void *, const char *);
typedef float (*GetBarValue)(void *);
typedef void (*SetBarValue)(void *, float);
typedef int (*GetChoice)(void *, int);
typedef void (*SetChoice)(void *, int, int);
static const char *const bars[] = {"DisplayOption_ReticleSize", "DisplayOption_ReticleOpacity",
                                   "DisplayOption_ReticleStyle", "DisplayOption_ReticleColor",
                                   "DisplayOption_ReticleOutline", "DisplayOption_ReticleThickness",
                                   "DisplayOption_ReticleGap"};

static void *widget(const char *name) {
    void *manager = *(void **)(image + 0x2aac8c0);
    return manager ? ((Lookup)(image + 0xef100))(manager, name) : NULL;
}
// Resolve each ID once per snapshot. Only return a complete set of seven
// distinct native controls. Missing vanilla neighbors are normal during load.
static int resolve_bars(void **rows) {
    void *sample = widget("DisplayOption_Brightness");
    void *option = widget("DisplayOption_Subtitles");
    if (!sample || !option || !*(void **)sample || !*(void **)option || *(void **)option == *(void **)sample)
        return 0;
    for (int i = 0; i < 7; ++i) {
        void *p = widget(bars[i]);
        void *type = i >= 2 && i <= 5 ? option : sample;
        if (!p || p == sample || p == option || *(void **)p != *(void **)type)
            return 0;
        for (int j = 0; j < i; ++j)
            if (p == rows[j])
                return 0;
        rows[i] = p;
    }
    // Some controls may be absent during menu construction. Still reject
    // every live stock alias including the conditional console rows.
    static const char *const other[] = {"DisplayOption_Contrast", "DisplayOption_Saturation",
                                        "DisplayOption_SubtitleScale",
                                        "DisplayOption_ObjectiveScale", "DisplayOption_HelpScale",
                                        "DisplayOption_MPKillEffect", "DisplayOption_Show_Radar",
                                        "DisplayOption_Show_Route", "DisplayOption_FPS",
                                        "DisplayOption_AntiAliasingPS4", "DisplayOption_MPBlips"};
    for (size_t i = 0; i < sizeof(other) / sizeof(*other); ++i) {
        void *stock = widget(other[i]);
        for (int j = 0; j < 7; ++j)
            if (stock == rows[j])
                return 0;
    }
    return 1;
}
static volatile LONG saved;
static SRWLOCK saveLock = SRWLOCK_INIT;
static void flush_choice(void) {
    int requested = pack(current());
    if (requested == InterlockedCompareExchange(&saved, 0, 0))
        return;
    AcquireSRWLockExclusive(&saveLock);
    requested = pack(current());
    if (requested != InterlockedCompareExchange(&saved, 0, 0)) {
        Settings s = unpack(requested);
        if (save_settings(s))
            InterlockedExchange(&saved, requested);
        else
            note("save-failed", s.size, s.opacity);
    }
    ReleaseSRWLockExclusive(&saveLock);
}
#include "display_callbacks.h"
typedef void (*DisplayCommand)(const DisplayEvent *);
typedef void (*RegisterCommand)(void *, const char *, DisplayCommand, void *);
#include "title.h"
static void label_check(const char *key, const char *expect, int index) {
    if (!world_started())
        return;
    const char *text = (const char *)(uintptr_t)call(0xcccff80b, (uint64_t[]){PTR(key)}, 1);
    BOOL found = text && !strcmp(text, expect);
    if (!found) {
        call(0xe457546c, (uint64_t[]){PTR(key), PTR(expect)}, 2);
        text = (const char *)(uintptr_t)call(0xcccff80b, (uint64_t[]){PTR(key)}, 1);
    }
    if (tracing)
        note("label-resolved", index, text && !strcmp(text, expect) ? (found ? 1 : 2) : 0);
}
static void bind_display(void) {
    void *layer = widget("OptionsLayer");
    if (layer == owner) {
        // Discovering OptionsLayer does not imply the list is constructed.
        // Never duplicate registrations or write over an active edit.
        if (layer)
            sync_display(layer, FALSE);
        return;
    }
    end_session();
    owner = layer;
    memset(displayed, 0, sizeof(displayed));
    ready = FALSE;
    if (!layer)
        return;
    label_check(bars[0], "Reticle Size", 0);
    label_check(bars[1], "Reticle Opacity", 1);
    label_check(bars[2], "Reticle Style", 2);
    label_check(bars[3], "Reticle Color", 3);
    label_check(bars[4], "Reticle Outline", 7);
    label_check(bars[5], "Thickness", 8);
    label_check(bars[6], "Classic Gap", 9);
    label_check("ReticleSection", "Aiming Reticle", 4);
    label_check("ReticleConfirmText", "Restore all aiming reticle settings?", 5);
    RegisterCommand add = (RegisterCommand)(image + 0xff3c0);
    add(layer, "ReticleDisplayOpened", opened_action, layer);
    add(layer, "ReticleSizeChanged", size_action, layer);
    add(layer, "ReticleOpacityChanged", opacity_action, layer);
    add(layer, "ReticleStyleChanged", style_action, layer);
    add(layer, "ReticleColorChanged", color_action, layer);
    add(layer, "ReticleRestoreDefaults", restore_action, layer);
    add(layer, "ReticleCommit", commit_action, layer);
    add(layer, "ReticleOutlineChanged", outline_action, layer);
    add(layer, "ReticleThicknessChanged", thickness_action, layer);
    add(layer, "ReticleGapChanged", gap_action, layer);
    add(layer, "ReticleSizeFocused", focus_size, layer);
    add(layer, "ReticleOpacityFocused", focus_opacity, layer);
    add(layer, "ReticleStyleFocused", focus_style, layer);
    add(layer, "ReticleColorFocused", focus_color, layer);
    add(layer, "ReticleOutlineFocused", focus_outline, layer);
    add(layer, "ReticleThicknessFocused", focus_thickness, layer);
    add(layer, "ReticleGapFocused", focus_gap, layer);
    add(layer, "ReticleDisplayShown", shown_action, layer);
    add(layer, "ReticleDisplayClosed", closed_action, layer);
    add(layer, "ReticleResetRequest", request_action, layer);
    add(layer, "ReticleResetDialog", confirm_action, layer);
    add(layer, "ReticleResetCancel", cancel_action, layer);
    add(layer, "ReticleResetYes", yes_action, layer);
    add(layer, "ReticleResetReturn", resume_action, layer);
    sync_display(layer, TRUE);
    note("display-bound", 1, 0);
}
static void script(void) {
    if (!ensure_mod())
        return;
    InterlockedExchange(&activeWorld, 1);
    while (InterlockedCompareExchange(&uiBusy, 0, 0))
        WaitScript(1);
    note("script-enter", 1, GetCurrentThreadId() == windowThread);
    int previous = hud_pack(stock_settings());
    ULONGLONG refresh = 0, nextBind = 0, retry = 0;
    for (;;) {
        ULONGLONG now = GetTickCount64();
        if (now >= nextBind) {
            bind_display();
            flush_choice();
            nextBind = now + 1000;
        }
        Settings s = current();
        int requested = hud_pack(s);
        if ((requested != previous || (requested != hud_pack(stock_settings()) && now >= refresh)) &&
            now >= retry && loaded("mp_HUD")) {
            if (publish_hud(s)) {
                previous = requested;
                refresh = now + 1500;
            } else {
                // In particular, retry a reset if the movie was reloading.
                retry = now + 250;
            }
        }
        WaitScript(80);
    }
}
