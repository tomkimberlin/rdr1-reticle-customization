// Run the production row callbacks against synthetic native controls. Engine
// dispatch, gamepad events and rendered text still require the game itself.
#include <assert.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include "../src/settings.h"
typedef int BOOL;
#define FALSE 0
#define TRUE 1
typedef float (*GetBarValue)(void *);
typedef void (*SetBarValue)(void *, float);
typedef struct {
    void **methods;
    float value;
} FakeBar;
static BOOL inSync, ready;
static int tracing;
static int layerObject;
static void *owner = &layerObject;
static int values, saved, writeCount;
static FakeBar controls[2];
static void *methods[152];
static int pack(Settings s) { return (s.size << 16) | s.opacity; }
static Settings current(void) { return (Settings){values >> 16, values & 65535}; }
static void InterlockedExchange(int *dst, int value) { *dst = value; }
static void note(const char *s, int a, int b) {
    (void)s;
    (void)a;
    (void)b;
}
static void *widget(const char *id) { return !strcmp(id, "OptionsLayer") ? owner : NULL; }
static int available = 1;
static void *bar(int index) { return available ? &controls[index] : NULL; }
static void flush_choice(void) {
    if (saved != values) {
        saved = values;
        writeCount++;
    }
}
#include "../src/display_callbacks.h"

static float get(void *p) { return ((FakeBar *)p)->value; }
static void set(void *p, float v) {
    ((FakeBar *)p)->value = v;
    // Deliberately raise a recursive onchanged during initialization/reset.
    if (p == controls)
        size_changed(owner);
    else
        opacity_changed(owner);
}
int main(void) {
    methods[0x480 / sizeof(void *)] = (void *)get;
    methods[0x4b8 / sizeof(void *)] = (void *)set;
    controls[0].methods = controls[1].methods = methods;
    DisplayEvent event = {.registeredLayer = owner};
    DisplayEvent stale = {.registeredLayer = &writeCount};
    assert(meter_step(-1) == -1 && meter_step(101) == -1 && meter_step(NAN) == -1);
    assert(!valid_settings((Settings){-1, 0}) && !valid_settings((Settings){270, 50}));
    assert(!valid_settings((Settings){100, 110}) && !valid_settings((Settings){110, -5}));
    size_action(NULL);
    opacity_action(NULL);
    restore_action(NULL);
    commit_action(NULL);
    size_action(&event);
    opacity_action(&event);
    restore_action(&event);
    restore_action(&stale);
    commit_action(&stale);
    opened_action(NULL);
    opened_action(&stale);
    assert(!ready);
    values = saved = pack((Settings){200, 100});
    opened_action(&event);
    assert(ready && controls[0].value == 0.75f && controls[1].value == 1 && !writeCount);
    for (int x = 0; x <= 20; x++) {
        for (int y = 0; y <= 20; y++) {
            set(&controls[0], x / 20.0f);
            set(&controls[1], y / 20.0f);
            size_action(&event);
            opacity_action(&event);
            Settings s = current();
            assert(s.size == 50 + 10 * x && s.opacity == 5 * y);
            int previous = writeCount;
            commit_action(&event);
            assert(saved == values && writeCount <= previous + 1);
            display_opened(owner);
            assert(fabsf(controls[0].value - x / 20.0f) < 1e-6f);
            assert(fabsf(controls[1].value - y / 20.0f) < 1e-6f);
            commit_action(&event);
            assert(writeCount <= previous + 1);
        }
    }
    // Match UIProgressBar accumulation, rather than exact rational inputs.
    float v = 0;
    for (int step = 0; step <= 20; step++, v += .05f) {
        set(&controls[0], v);
        set(&controls[1], v);
        assert(current().size == 50 + step * 10 && current().opacity == step * 5);
    }
    for (int step = 20; step >= 0; step--, v -= .05f) {
        if (step == 20)
            v = 1;
        set(&controls[0], v);
        set(&controls[1], v);
        assert(current().size == 50 + step * 10 && current().opacity == step * 5);
    }
    values = pack((Settings){140, 65});
    display_opened(owner);
    int before = values;
    set(&controls[0], NAN);
    set(&controls[1], INFINITY);
    set(&controls[0], 0.027f);
    set(&controls[1], -0.5f);
    assert(values == before);
    controls[0].value = 0;
    size_changed((void *)&before);
    assert(values == before);
    controls[1].value = 1.1f;
    opacity_action(&event);
    assert(values == before);
    available = 0;
    size_action(&event);
    opacity_action(&event);
    assert(values == before);
    display_opened(owner);
    assert(!ready);
    size_changed(owner);
    assert(values == before);
    available = 1;
    display_opened(owner);
    restore_action(&event);
    assert(saved == pack(stock_settings()));
    commit_action(&event);
    assert(saved == pack(stock_settings()) && controls[0].value == 0.25f &&
           controls[1].value == 1.0f);
    values = saved;
    display_opened(owner);
    assert(values == pack(stock_settings()));
    size_action(&event);
    opacity_action(&event);
    commit_action(&event);
    assert(saved == pack(stock_settings()));
    puts("PASS: production callback model, 441 pairs, reentrant initialization, bounds, failed "
         "widget lookup, foreign event, commit, reopen and default reset");
}
