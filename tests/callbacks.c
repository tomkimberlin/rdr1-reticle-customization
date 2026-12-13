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
typedef int (*GetChoice)(void *, int);
typedef void (*SetChoice)(void *, int, int);
typedef struct {
    void **methods;
    float value;
} FakeBar;
static BOOL inSync, ready;
static int tracing;
static int layerObject;
static void *owner = &layerObject;
static int values, saved, writeCount;
static FakeBar controls[7];
static void *methods[152];
static Settings current(void) { return unpack(values); }
static void InterlockedExchange(int *dst, int value) { *dst = value; }
static void note(const char *s, int a, int b) {
    (void)s;
    (void)a;
    (void)b;
}
static void *widget(const char *id) { return !strcmp(id, "OptionsLayer") ? owner : NULL; }
static int available = 1;
static int resolve_bars(void **rows) {
    for (int i = 0; i < 7; ++i)
        rows[i] = &controls[i];
    return available;
}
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
    on_change(owner, (int)((FakeBar *)p - controls));
}
static int option(void *p,int flags){assert(flags==0);return (int)get(p);}
static void select_option(void *p,int index,int flags){assert(flags==0);set(p,(float)index);}
static void input(void *p, float v) {
    const int n = (int)((FakeBar *)p - controls);
    DisplayEvent event = {.registeredLayer = owner};
    static void (*const focus[])(const DisplayEvent *) = {
        focus_size,focus_opacity,focus_style,focus_color,focus_outline,focus_thickness,focus_gap
    };
    focus[n](&event);
    set(p,v);
}
int main(void) {
    methods[0x410/sizeof(void*)]=(void*)option;
    methods[0x468/sizeof(void*)]=(void*)select_option;
    controls[6].methods=methods;
    methods[0x480 / sizeof(void *)] = (void *)get;
    methods[0x4b8 / sizeof(void *)] = (void *)set;
    controls[0].methods = controls[1].methods = controls[2].methods = controls[3].methods =
        controls[4].methods = controls[5].methods = methods;
    DisplayEvent event = {.registeredLayer = owner};
    DisplayEvent stale = {.registeredLayer = &writeCount};
    for (int step = 0; step <= 20; ++step) {
        float grid = (float)step * 5;
        assert(meter_step(grid + 0.0005f) == step && meter_step(grid - 0.0005f) == step);
        if (step < 20)
            assert(meter_step(grid + 0.505f) == step && meter_step(grid + 0.52f) == -1);
        if (step > 0)
            assert(meter_step(grid - 0.505f) == step && meter_step(grid - 0.52f) == -1);
    }
    assert(meter_step(-1) == -1 && meter_step(101) == -1 && meter_step(NAN) == -1);
    assert(!valid_settings((Settings){-1, 0, 0, 0,1,1,2}) && !valid_settings((Settings){270, 50, 0, 0,1,1,2}));
    assert(!valid_settings((Settings){100, 110, 0, 0,1,1,2}) &&
           !valid_settings((Settings){110, -5, 0, 0,1,1,2}));
    size_action(NULL);
    opacity_action(NULL);
    restore_action(NULL);
    commit_action(NULL);
    resume_action(NULL);
    size_action(&event);
    opacity_action(&event);
    restore_action(&event);
    restore_action(&stale);
    commit_action(&stale);
    opened_action(NULL);
    shown_action(NULL);
    closed_action(NULL);
    cancel_action(NULL);
    opened_action(&stale);
    assert(!ready);
    values = saved = pack((Settings){200, 100, 0, 0,1,1,2});
    opened_action(&event);
    assert(ready && controls[0].value == 0.75f && controls[1].value == 1 && !writeCount);
    style_action(NULL);
    color_action(NULL);
    for (int style = 0; style < 2; ++style)
        for (int color = 0; color < 5; ++color) {
            focus_style(&event);
            controls[2].value = style;
            style_action(&event);
            focus_color(&event);
            controls[3].value = color;
            color_action(&event);
            for (int x = 0; x <= 20; x++) {
                for (int y = 0; y <= 20; y++) {
                    input(&controls[0], x / 20.0f);
                    input(&controls[1], y / 20.0f);
                    opacity_action(&event);
                    Settings s = current();
                    assert(s.style == style && s.color == color);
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
            assert(controls[2].value == style && controls[3].value == color);
        }
    for (int outline = 0; outline < 2; ++outline)
        for (int thickness = 0; thickness < 4; ++thickness) {
            input(&controls[2], 1);
            input(&controls[4], outline);
            outline_action(&event);
            focus_thickness(&event);
            thickness_action(&event);
            input(&controls[5], (thickness + 1) % 4);
            assert(current().outline == outline && current().thickness == thickness);
            input(&controls[2], 0);
            int unchanged = values;
            input(&controls[5], thickness == 0 ? 1 : 0);
            assert(values == unchanged && controls[5].value == 4);
            assert(current().outline == outline && current().style == 0);
            input(&controls[2], 1);
            commit_action(&event);
            display_opened(owner);
            assert(current().thickness == thickness && saved == values);
        }
    for(int gap=0;gap<=10;gap++){
        input(&controls[6],gap/10.f);
        gap_action(&event);
        assert(current().gap==gap);
        input(&controls[2],0);
        input(&controls[6],gap?0:1);
        assert(current().gap==gap && controls[6].value==gap/10.f);
        input(&controls[2],1);
    }
    input(&controls[5],3);input(&controls[5],4);
    assert(current().thickness==3 && controls[5].value==0);
    input(&controls[5],4);
    assert(current().thickness==2 && controls[5].value==3);
    int oldChoice = values;
    for(int i=2;i<=5;i++)input(&controls[i],8);
    input(&controls[6],.35f);
    assert(oldChoice == values);
    request_action(&event);
    confirm_action(&event);
    yes_action(&event);
    restore_action(&event);
    assert(controls[2].value == 0 && controls[3].value == 0);
    assert(controls[4].value == 1 && controls[5].value == 4 && controls[6].value==.2f);
    // Match UIProgressBar accumulation, rather than exact rational inputs.
    float v = 0;
    for (int step = 0; step <= 20; step++, v += .05f) {
        input(&controls[0], v);
        input(&controls[1], v);
        assert(current().size == 50 + step * 10 && current().opacity == step * 5);
    }
    for (int step = 20; step >= 0; step--, v -= .05f) {
        if (step == 20)
            v = 1;
        input(&controls[0], v);
        input(&controls[1], v);
        assert(current().size == 50 + step * 10 && current().opacity == step * 5);
    }
    values = pack((Settings){140, 65, 0, 0,1,1,2});
    display_opened(owner);
    int before = values;
    input(&controls[0], NAN);
    input(&controls[1], INFINITY);
    input(&controls[0], 0.027f);
    input(&controls[1], -0.5f);
    assert(values == before);
    controls[0].value = 0;
    on_change((void *)&before, 0);
    assert(values == before);
    focus_opacity(&event);
    controls[1].value = 1.1f;
    opacity_action(&event);
    assert(values == before);
    available = 0;
    size_action(&event);
    opacity_action(&event);
    assert(values == before);
    display_opened(owner);
    assert(!ready);
    on_change(owner, 0);
    assert(values == before);
    available = 1;
    display_opened(owner);
    focus_gap(&event);
    request_action(&event);
    confirm_action(&event);
    yes_action(&event);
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
    puts("PASS: production callback model, 4410 combinations, reentrant initialization, bounds, "
         "failed "
         "widget lookup, foreign event, commit, reopen and default reset");
}
