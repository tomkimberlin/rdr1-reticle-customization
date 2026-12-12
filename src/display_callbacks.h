static BOOL matches(void *layer) {
    return layer && layer == owner && widget("OptionsLayer") == layer;
}
// Remember identities only, never dereference a cached widget pointer.
static void *displayed[4];
static void sync_display(void *layer, BOOL force) {
    if (inSync || !matches(layer))
        return;
    void *rows[4];
    if (!resolve_bars(rows)) {
        if (tracing && (ready || force))
            note("controls-pending", 0, 0);
        ready = FALSE;
        return;
    }
    if (ready && !force && !memcmp(rows, displayed, sizeof(rows)))
        return;
    ready = FALSE;
    Settings s = current();
    float meter[] = {(s.size - 50) / 200.0f, s.opacity / 100.0f, (float)s.style,
                     s.color / 4.0f};
    inSync = TRUE;
    for (int i = 0; i < 4; ++i) {
        void *p = rows[i];
        ((SetBarValue)(*(void ***)p)[0x4b8 / sizeof(void *)])(p, meter[i]);
        displayed[i] = p;
    }
    inSync = FALSE;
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
    void *rows[4];
    // A rebuilt row can emit its default value before the first onshow.
    // Seed it from the sidecar instead of accepting that synthetic change.
    if (!resolve_bars(rows) || memcmp(rows, displayed, sizeof(rows))) {
        sync_display(layer, FALSE);
        return;
    }
    void *p = rows[which];
    float value = ((GetBarValue)(*(void ***)p)[0x480 / sizeof(void *)])(p);
    int step = meter_step(value * 100.0f);
    if (step < 0)
        return;
    if (tracing)
        note("bar-change-value", which, step);
    Settings s = current();
    if (which == 0)
        s.size = size_from_step(step);
    else if (which == 1)
        s.opacity = opacity_from_step(step);
    else if (which == 2 && step % 20 == 0)
        s.style = step / 20;
    else if (which == 3 && step % 5 == 0)
        s.color = step / 5;
    else
        return;
    choose(s);
}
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
        on_change(event->registeredLayer, 0);
}
static void opacity_action(const DisplayEvent *event) {
    if (event)
        on_change(event->registeredLayer, 1);
}
static void style_action(const DisplayEvent *event) {
    if (event)
        on_change(event->registeredLayer, 2);
}
static void color_action(const DisplayEvent *event) {
    if (event)
        on_change(event->registeredLayer, 3);
}
static void restore_action(const DisplayEvent *event) {
    if (event)
        restore(event->registeredLayer);
}
static void commit_action(const DisplayEvent *event) {
    if (event)
        commit(event->registeredLayer);
}
