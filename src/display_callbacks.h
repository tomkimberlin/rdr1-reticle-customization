// Remember identities only, never dereference a cached widget pointer.
static void *displayed[7];
// The native row owns navigation. Its child owns the change command.
// A cached widget address alone cannot authorize an edit.
static int focused = -1;
// A dialog suspends the last native row. This is never edit authority.
static int suspended = -1;
// Widget availability and input ownership are independent. Only focus of
// the Display list opens a session. A visibility refresh or poll cannot.
static enum { INACTIVE, OPENING, EDITABLE, REQUESTING, REQUESTED, CONFIRMING, ACCEPTING } phase;
static unsigned lifetime;
static void revoke_input(void) {
    ++lifetime;
    phase = INACTIVE;
    focused = -1;
}
static void end_session(void) {
    revoke_input();
    suspended = -1;
}
static BOOL matches(void *layer) {
    if (!layer || layer != owner)
        return FALSE;
    unsigned before = lifetime;
    if (widget("OptionsLayer") == layer)
        return before == lifetime;
    // A disappearing owner is a boundary even between polling ticks.
    end_session();
    return FALSE;
}
// The stock Display menu passes a zero secondary argument for UIOption
// selection. Use its own choice methods only after validating the type.
static int model_step(Settings s, int which) {
    int steps[] = {(s.size - 50) / 10, s.opacity / 5, s.style, s.color, s.outline,
                   s.style ? (s.thickness + 1) % 4 : 4, s.gap * 2};
    return steps[which];
}
static int read_step(void *p, int which) {
    void **methods = *(void ***)p;
    if (which >= 2 && which <= 5)
        return ((GetChoice)methods[0x410 / sizeof(void *)])(p, 0);
    return meter_step(((GetBarValue)methods[0x480 / sizeof(void *)])(p) * 100.0f);
}
static BOOL show_control(void *p, int which, Settings s) {
    unsigned before = lifetime;
    inSync = TRUE;
    void **methods = *(void ***)p;
    int step = model_step(s, which);
    if (which >= 2 && which <= 5)
        ((SetChoice)methods[0x468 / sizeof(void *)])(p, step, 0);
    else
        ((SetBarValue)methods[0x4b8 / sizeof(void *)])(p, step / 20.0f);
    inSync = FALSE;
    // A native setter can synchronously close the list. Stop before
    // touching another widget or committing the interrupted change.
    return before == lifetime;
}
// Supply the movie with the same model as its controls before scrolling.
// Never give these optional data-only controls input, edit or save authority.
// Resolve fresh on this UI turn. No readback widget pointer survives the call.
static BOOL paint_choice(void *p, int value) {
    unsigned before = lifetime;
    inSync = TRUE;
    void **methods = *(void ***)p;
    ((SetChoice)methods[0x468 / sizeof(void *)])(p, value, 0);
    inSync = FALSE;
    return before == lifetime;
}
static BOOL paint_readback(void **rows, Settings s) {
    if (phase != OPENING && phase != EDITABLE)
        return TRUE;
    static const char *const names[8] = {
        "RRPreview0","RRPreview1","RRPreview2","RRPreview3",
        "RRPreview4","RRPreview5","RRPreview6","RRPreviewReady"
    };
    // Exactly the same discrete steps used by the editable controls.
    // Gap uses eleven options, one per ten percent.
    const int indices[7] = {s.style, s.color, model_step(s, 0), model_step(s, 1),
                            s.outline, model_step(s, 5), s.gap};
    static const char *const stock[] = {
        "DisplayOption_Brightness","DisplayOption_Subtitles",
        "DisplayOption_Contrast","DisplayOption_Saturation","DisplayOption_SubtitleScale",
        "DisplayOption_ObjectiveScale","DisplayOption_HelpScale","DisplayOption_MPKillEffect",
        "DisplayOption_Show_Radar","DisplayOption_Show_Route","DisplayOption_FPS",
        "DisplayOption_AntiAliasingPS4","DisplayOption_MPBlips"
    };
    unsigned before = lifetime;
    void *out[8];
    for (int i = 0; i < 8; ++i) {
        void *p = widget(names[i]);
        if (before != lifetime)
            return FALSE;
        if (!p || *(void **)p != *(void **)rows[2])
            return TRUE;
        for (int j = 0; j < 7; ++j)
            if (p == rows[j])
                return TRUE;
        for (int j = 0; j < i; ++j)
            if (p == out[j])
                return TRUE;
        out[i] = p;
    }
    for (size_t i = 0; i < sizeof(stock) / sizeof(*stock); ++i) {
        void *p = widget(stock[i]);
        if (before != lifetime)
            return FALSE;
        for (int j = 0; j < 8; ++j)
            if (p == out[j])
                return TRUE;
    }
    // A two-choice private status field publishes only a complete group.
    if (!paint_choice(out[7], 0))
        return FALSE;
    for (int i = 0; i < 7; ++i)
        if (!paint_choice(out[i], indices[i]))
            return FALSE;
    return paint_choice(out[7], 1);
}
static BOOL paint_controls(void **rows, Settings s) {
    ready = FALSE;
    for (int i = 0; i < 7; ++i)
        if (!show_control(rows[i], i, s))
            return FALSE;
    if (!paint_readback(rows, s))
        return FALSE;
    memcpy(displayed, rows, sizeof(displayed));
    ready = TRUE;
    note("display-synced", s.size, s.opacity);
    return TRUE;
}
static void sync_display(void *layer, BOOL force) {
    if (inSync || !matches(layer))
        return;
    void *rows[7];
    unsigned before = lifetime;
    BOOL found = resolve_bars(rows);
    if (before != lifetime)
        return;
    if (!found) {
        if (tracing && (ready || force))
            note("controls-pending", 0, 0);
        if (ready)
            end_session();
        ready = FALSE;
        return;
    }
    BOOL same = ready && !memcmp(rows, displayed, sizeof(rows));
    if (same && !force)
        return;
    if (ready && !same)
        end_session();
    if (paint_controls(rows, current()) && phase == OPENING)
        phase = EDITABLE;
}
static void display_opened(void *layer) {
    if (inSync || !matches(layer))
        return;
    end_session();
    // Arm before the first setter so a nested Close can revoke even a
    // fresh open. A later poll can finish only a still-pending open.
    ready = FALSE;
    phase = OPENING;
    sync_display(layer, TRUE);
    if (phase != INACTIVE)
        note("display-opened", ready, 0);
}
static void choose(Settings s) {
    if (!valid_settings(s) || pack(s) == pack(current()))
        return;
    InterlockedExchange(&values, pack(s));
    note("display-choice", s.size, s.opacity);
}
// A rebuild can deliver a synthetic change or a late confirmation.
// Re-seed the replacement widgets and discard that event.
static BOOL current_controls(void *layer, void **rows) {
    if (!ready || inSync || !matches(layer))
        return FALSE;
    unsigned before = lifetime;
    BOOL found = resolve_bars(rows);
    if (before != lifetime)
        return FALSE;
    if (found && !memcmp(rows, displayed, sizeof(displayed)))
        return TRUE;
    end_session();
    sync_display(layer, FALSE);
    return FALSE;
}
static void on_change(void *layer, int which) {
    if (tracing)
        note("bar-change-event", which, inSync ? 2 : (ready ? 1 : 0));
    void *rows[7];
    if (!inSync && layer == owner)
        suspended = -1;
    if (phase != EDITABLE || !current_controls(layer, rows))
        return;
    if (which != focused || which < 0 || which >= 7) {
        if (tracing)
            note("focus-mismatch", focused, which);
        // Reject the edit and restore the native controls from our last
        // coherent snapshot. No remapping, guessing or stock setters.
        focused = -1;
        sync_display(layer, TRUE);
        return;
    }
    void *p = rows[which];
    Settings s = current();
    unsigned before = lifetime;
    int step = read_step(p, which);
    if (step < 0 || before != lifetime || focused != which || phase != EDITABLE)
        return;
    if (tracing)
        note("bar-change-value", which, step);
    if (which == 0)
        s.size = size_from_step(step);
    else if (which == 1)
        s.opacity = opacity_from_step(step);
    else if (which == 2 && step <= 1) {
        if (s.style == step)
            return;
        s.style = step;
        if (!show_control(rows[5], 5, s))
            return;
    } else if (which == 3 && step <= 4)
        s.color = step;
    else if (which == 4 && step <= 1)
        s.outline = step;
    else if (which == 5 || which == 6) {
        if (s.style && which == 6 && !(step % 2))
            s.gap = step / 2;
        else if (s.style && which == 5 && step < 4)
            s.thickness = (step + 3) % 4;
        else {
            // Skip the locked label on wrap. Keep both rows navigable
            // but undo any attempted change while Dot is active.
            if (s.style && which == 5 && step == 4)
                s.thickness = s.thickness == 2 ? 3 : s.thickness == 3 ? 2 : s.thickness;
            if (!show_control(p, which, s))
                return;
        }
    } else
        return;
    choose(s);
    paint_readback(rows, s);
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
static void outline_action(const DisplayEvent *event) {
    if (event)
        on_change(event->registeredLayer, 4);
}
static void thickness_action(const DisplayEvent *event) {
    if (event)
        on_change(event->registeredLayer, 5);
}
static void gap_action(const DisplayEvent *event) {
    if (event)
        on_change(event->registeredLayer, 6);
}
static BOOL owned(const DisplayEvent *event) {
    return event && !inSync && matches(event->registeredLayer);
}
static void closed_action(const DisplayEvent *event) {
    // Close can interrupt the first lookup before Open is armed.
    // Revoke on the registered owner alone. Do not recurse into lookup.
    if (!event || !owner || event->registeredLayer != owner)
        return;
    BOOL active = phase != INACTIVE;
    end_session();
    if (inSync) {
        ready = FALSE;
        return;
    }
    if (!active)
        return;
    flush_choice();
    note("display-closed", 0, 0);
}
static void shown_action(const DisplayEvent *event) {
    if (owned(event)) {
        closed_action(event);
        sync_display(event->registeredLayer, TRUE);
    }
}
// A real row transition can arrive even during a setter. Unlike an
// in-sync value notification it always invalidates the suspended row.
static void discard_return(const DisplayEvent *event) {
    if (event && event->registeredLayer == owner)
        suspended = -1;
}
static void commit_action(const DisplayEvent *event) {
    discard_return(event);
    if (owned(event) && phase != INACTIVE) {
        focused = -1;
        flush_choice();
    }
}
static void request_action(const DisplayEvent *event) {
    if (phase != EDITABLE || focused < 0 || inSync || !event ||
        !owner || event->registeredLayer != owner)
        return;
    // Record the pending request before the first reentrant lookup.
    // It can be canceled here, but cannot authorize a dialog yet.
    void *rows[7];
    int from = focused;
    suspended = from;
    focused = -1;
    phase = REQUESTING;
    if (current_controls(event->registeredLayer, rows)) {
        phase = REQUESTED;
        note("reset-request", from, 0);
    } else if (phase == REQUESTING)
        end_session();
}
static void confirm_action(const DisplayEvent *event) {
    void *rows[7];
    if (!owned(event))
        return;
    // Even an unexpected dialog interrupts editing. It cannot arm Reset.
    focused = -1;
    if (phase == REQUESTED && current_controls(event->registeredLayer, rows)) {
        phase = CONFIRMING;
        note("reset-dialog", 1, 0);
    } else
        suspended = -1;
}
static void cancel_action(const DisplayEvent *event) {
    if (!event || !owner || event->registeredLayer != owner ||
        (phase != REQUESTING && phase != REQUESTED && phase != CONFIRMING && phase != ACCEPTING))
        return;
    // Revoke before validating the layer. Even that lookup can dispatch
    // a queued acceptance. Only a surviving owner can resume editing.
    if (phase != CONFIRMING)
        suspended = -1;
    revoke_input();
    if (matches(event->registeredLayer)) {
        phase = EDITABLE;
        note("reset-cancel", 0, 0);
    }
}
// Only the native Yes transition emits both actions in order. A lone
// Restore from an earlier dialog must not accept a newly opened prompt.
static void yes_action(const DisplayEvent *event) {
    if (phase == CONFIRMING && !inSync && event && owner && event->registeredLayer == owner)
        phase = ACCEPTING;
}
static void restore_action(const DisplayEvent *event) {
    void *rows[7];
    if (phase != ACCEPTING || !event || !current_controls(event->registeredLayer, rows))
        return;
    // Consume the dialog first. Neither nested widget updates nor a
    // queued event from the old row can carry a second change.
    // Invalidate any outer Restore suspended inside the same lookup.
    revoke_input();
    phase = EDITABLE;
    Settings defaults = stock_settings();
    if (!paint_controls(rows, defaults))
        return;
    choose(defaults);
    flush_choice();
    note("reset-accepted", 1, 0);
}

// Both player responses end with Exit(box), then this command. Hide,
// Cancel, a queued Restore or a setter alone cannot resume the row.
// The PC list keeps its highlight and may send no new onfocused.
static void resume_action(const DisplayEvent *event) {
    if (phase != EDITABLE || inSync || suspended < 0 || !event || !owner ||
        event->registeredLayer != owner)
        return;
    int from = suspended;
    unsigned before = lifetime;
    enum { CHECKING = -2 };
    suspended = CHECKING; // Consume once, including across a reentrant lookup.
    void *rows[7];
    if (!current_controls(owner, rows) || suspended != CHECKING)
        return;
    int step = read_step(rows[from], from);
    if (before != lifetime || suspended != CHECKING)
        return;
    suspended = -1;
    if (step == model_step(current(), from)) {
        focused = from;
        note("row-resume", from, step);
    }
}

// Called by the containing row before focus(child) in the retail list.
static void focus_row(const DisplayEvent *event, int which) {
    discard_return(event);
    if ((phase != EDITABLE && phase != OPENING) || !owned(event))
        return;
    focused = -1;
    // The movie can be replaced while all widget addresses survive.
    sync_display(event->registeredLayer, TRUE);
    if (phase == EDITABLE && ready)
        focused = which;
    if (tracing)
        note("row-focus", which, focused);
}
static void focus_size(const DisplayEvent *e) { focus_row(e, 0); }
static void focus_opacity(const DisplayEvent *e) { focus_row(e, 1); }
static void focus_style(const DisplayEvent *e) { focus_row(e, 2); }
static void focus_color(const DisplayEvent *e) { focus_row(e, 3); }
static void focus_outline(const DisplayEvent *e) { focus_row(e, 4); }
static void focus_thickness(const DisplayEvent *e) { focus_row(e, 5); }
static void focus_gap(const DisplayEvent *e) { focus_row(e, 6); }
