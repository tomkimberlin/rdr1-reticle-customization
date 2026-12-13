#pragma once
#include <math.h>
typedef struct {
    int size;
    int opacity;
    int style;
    int color;
    int thickness;
    int outline;
    int gap;
} Settings;
static inline Settings stock_settings(void) { return (Settings){100, 100, 0, 0, 0, 1, 2}; }
static inline int valid_settings(Settings s) {
    return s.size >= 50 && s.size <= 250 && (s.size - 50) % 10 == 0 && s.opacity >= 0 &&
           s.opacity <= 100 && s.opacity % 5 == 0 && (s.style == 0 || s.style == 1) &&
           s.color >= 0 && s.color <= 4 && s.thickness >= 0 && s.thickness <= 3 &&
           (s.outline == 0 || s.outline == 1) && s.gap >= 0 && s.gap <= 10;
}
static inline int meter_step(float value) {
    if (!isfinite(value) || value < -0.001f || value > 100.001f)
        return -1;
    int step = (int)(value / 5.0f + 0.5f);
    return fabsf(value - 5.0f * step) < 0.51f ? step : -1;
}
static inline int size_from_step(int step) { return 50 + 10 * step; }
static inline int opacity_from_step(int step) { return 5 * step; }

// Memory only. The gap is a slider index, with 2 preserving the old mesh.
static inline int pack(Settings s) {
    return (s.gap << 24) | (s.size << 16) | (s.style << 15) | (s.thickness << 13) |
           (s.outline << 12) | (s.color << 8) | s.opacity;
}
static inline Settings unpack(int n) {
    return (Settings){(n >> 16) & 255, n & 255, (n >> 15) & 1, (n >> 8) & 15, (n >> 13) & 3, (n >> 12) & 1, n >> 24};
}
// The movie needs only the active shape. Each shape has an outlined
// and a plain frame. Dot ignores the remembered Classic thickness.
static inline int hud_pack(Settings s) {
    // One exact 24-bit float. The variant fits in 90 states, with 5 colors.
    int shape = s.style ? 1 + s.thickness + 4 * s.gap : 0;
    int variant = shape * 2 + !s.outline;
    return (s.size << 16) + variant * 640 + s.color * 128 + s.opacity;
}
