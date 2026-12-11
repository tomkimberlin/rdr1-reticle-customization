static BOOL matches(void *layer) {
    return layer && layer == owner && widget("OptionsLayer") == layer;
}
// Remember identities only, never dereference a cached widget pointer.
static void *displayed[2];
static void sync_display(void *layer, BOOL force) {
    if (inSync || !matches(layer))
        return;
    void *size = bar(0), *opacity = bar(1);
    if (!size || !opacity) {
        if (tracing && (ready || force))
            note("controls-pending", !!size, !!opacity);
        ready = FALSE;
        return;
    }
    if (!force && ready && size == displayed[0] && opacity == displayed[1])
        return;
    ready = FALSE;
    Settings s = current();
    inSync = TRUE;
    ((SetBarValue)(*(void ***)size)[0x4b8 / sizeof(void *)])(size, (s.size - 50) / 200.0f);
    ((SetBarValue)(*(void ***)opacity)[0x4b8 / sizeof(void *)])(opacity, s.opacity / 100.0f);
    inSync = FALSE;
    displayed[0] = size;
    displayed[1] = opacity;
    ready = TRUE;
    note("display-opened", s.size, s.opacity);
}
static void display_opened(void *layer) { sync_display(layer, TRUE); }
static void choose(Settings s) {
    if (!valid_settings(s) || pack(s) == pack(current()))
        return;
    InterlockedExchange(&values, pack(s));
    note("display-choice", s.size, s.opacity);
}
static void on_change(void *layer, int which) {
    if (tracing)
        note("bar-change-event", which, inSync ? 2 : (ready ? 1 : 0));
    if (!ready || inSync || !matches(layer))
        return;
    void *p = bar(which);
    // A rebuilt row can emit its default value before the first onshow.
    // Seed it from the sidecar instead of accepting that synthetic change.
    if (!p || p != displayed[which] || bar(1 - which) != displayed[1 - which]) {
        sync_display(layer, FALSE);
        return;
    }
    float value = ((GetBarValue)(*(void ***)p)[0x480 / sizeof(void *)])(p);
    if (!isfinite(value) || value < -0.00001f || value > 1.00001f)
        return;
    if (tracing)
        note("bar-change-value", which, (int)(value * 1000.0f));
    int step = meter_step(fminf(1.0f, fmaxf(0.0f, value)) * 100.0f);
    if (step < 0)
        return;
    Settings s = current();
    if (which == 0)
        s.size = size_from_step(step);
    else
        s.opacity = opacity_from_step(step);
    choose(s);
}
static void size_changed(void *layer) { on_change(layer, 0); }
static void opacity_changed(void *layer) { on_change(layer, 1); }
static void restore(void *layer) {
    if (!ready || inSync || !matches(layer))
        return;
    choose(stock_settings());
    display_opened(layer);
    flush_choice();
}

static void commit(void *layer) {
    if (!matches(layer))
        return;
    flush_choice();
}

// The stock SyncOptionsFromGame / OnConfigChanged command thunks obtain the
// instance supplied at registration from the event's fourth pointer slot.
typedef struct {
    void *reserved[3];
    void *registeredLayer;
} DisplayEvent;
_Static_assert(offsetof(DisplayEvent, registeredLayer) == 24, "Unexpected Display command ABI");
static void opened_action(const DisplayEvent *event) {
    if (event)
        display_opened(event->registeredLayer);
}
static void size_action(const DisplayEvent *event) {
    if (event)
        size_changed(event->registeredLayer);
}
static void opacity_action(const DisplayEvent *event) {
    if (event)
        opacity_changed(event->registeredLayer);
}
static void restore_action(const DisplayEvent *event) {
    if (event)
        restore(event->registeredLayer);
}
static void commit_action(const DisplayEvent *event) {
    if (event)
        commit(event->registeredLayer);
}
