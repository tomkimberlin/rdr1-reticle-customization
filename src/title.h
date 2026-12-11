// Cold title menus run before RedHook schedules the gameplay script.
// This file schedules a timer on the verified game's own window thread.
// The background task performs file verification and scheduling only.
// It never reads the menu, calls game functions or accesses input.
static INIT_ONCE initOnce = INIT_ONCE_STATIC_INIT;
static volatile LONG activeWorld, uiBusy;
static BOOL CALLBACK initialize_mod(PINIT_ONCE once, PVOID parameter, PVOID *result) {
    (void)once;
    (void)parameter;
    (void)result;
    if (!init_paths())
        return FALSE;
    note("initializing", 1, 0);
    if (!verify_exe())
        return FALSE;
    image = (BYTE *)GetModuleHandleW(NULL);
    InterlockedExchange(&values, pack(read_settings()));
    InterlockedExchange(&saved, pack(current()));
    note("host-verified", 1, 0);
    return TRUE;
}
static BOOL ensure_mod(void) { return InitOnceExecuteOnce(&initOnce, initialize_mod, NULL, NULL); }
static BOOL world_started(void) { return InterlockedCompareExchange(&activeWorld, 0, 0) != 0; }
static void bind_display(void);
static HWND titleWindow;
static DWORD windowThread;
static HHOOK oneShot;
static UINT_PTR timerID;
static BOOL own_window(HWND w) {
    DWORD pid = 0;
    return w && GetWindowThreadProcessId(w, &pid) == windowThread && pid == GetCurrentProcessId();
}
static void CALLBACK menu_tick(HWND unused, UINT message, UINT_PTR timer, DWORD timestamp) {
    (void)unused;
    (void)message;
    (void)timestamp;
    if (!timerID || timer != timerID || GetCurrentThreadId() != windowThread)
        return;
    if (world_started() || !own_window(titleWindow)) {
        KillTimer(NULL, timerID);
        timerID = 0;
        note("title-stop", world_started(), 0);
        return;
    }
    if (GetActiveWindow() != titleWindow || IsIconic(titleWindow))
        return;
    if (InterlockedCompareExchange(&uiBusy, 1, 0) != 0)
        return;
    if (!world_started()) {
        bind_display();
        flush_choice();
    }
    InterlockedExchange(&uiBusy, 0);
}
// One local dispatch notification starts a windowless timer, then detaches.
// No message contents are inspected or modified. No cross-process module,
// global subscription, message posting, key or mouse monitoring.
static LRESULT CALLBACK start_title_timer(int code, WPARAM w, LPARAM l) {
    if (code == HC_ACTION && GetCurrentThreadId() == windowThread && own_window(titleWindow)) {
        HHOOK token = InterlockedExchangePointer((PVOID volatile *)&oneShot, NULL);
        if (token) {
            UnhookWindowsHookEx(token);
            if (!world_started()) {
                timerID = SetTimer(NULL, 0, 500, menu_tick);
                note("title-timer", timerID != 0, 0);
            }
        }
    }
    return CallNextHookEx(NULL, code, w, l);
}
static DWORD WINAPI prepare_title(void *unused) {
    (void)unused;
    if (!ensure_mod())
        return 0;
    // Require a visible main window belonging to this RDR.exe. Ignore all
    // other applications and never register against thread zero.
    for (int attempt = 0; attempt < 240 && !world_started(); attempt++) {
        Sleep(250);
        HWND active = GetForegroundWindow();
        DWORD pid = 0;
        if (!active)
            continue;
        DWORD tid = GetWindowThreadProcessId(active, &pid);
        if (!tid || pid != GetCurrentProcessId() || !IsWindowVisible(active))
            continue;
        RECT area;
        if (!GetClientRect(active, &area) || area.right < 800 || area.bottom < 500)
            continue;
        WCHAR name[96];
        if (GetWindowTextW(active, name, 96) < 19 || wcsncmp(name, L"Red Dead Redemption", 19))
            continue;
        titleWindow = active;
        windowThread = tid;
        if (!own_window(active) || world_started())
            break;
        HHOOK local = SetWindowsHookExW(WH_CALLWNDPROCRET, start_title_timer, NULL, tid);
        note("title-schedule", local != NULL, 0);
        if (!local)
            break;
        InterlockedExchangePointer((PVOID volatile *)&oneShot, local);
        for (int i = 0; i < 200 && !world_started(); i++) {
            Sleep(50);
            if (!InterlockedCompareExchangePointer((PVOID volatile *)&oneShot, NULL, NULL))
                return 0;
        }
        HHOOK token = InterlockedExchangePointer((PVOID volatile *)&oneShot, NULL);
        if (token)
            UnhookWindowsHookEx(token);
        break;
    }
    note("title-finished", world_started(), 0);
    return 0;
}
