#pragma once
#include <math.h>
typedef struct {
    int size;
    int opacity;
    int style;
    int color;
} Settings;
static inline Settings stock_settings(void) { return (Settings){100, 100, 0, 0}; }
static inline int valid_settings(Settings s) {
    return s.size >= 50 && s.size <= 250 && (s.size - 50) % 10 == 0 && s.opacity >= 0 &&
           s.opacity <= 100 && s.opacity % 5 == 0 && (s.style == 0 || s.style == 1) &&
           s.color >= 0 && s.color <= 4;
}
static inline int meter_step(float value) {
    if (!isfinite(value) || value < -0.001f || value > 100.001f)
        return -1;
    int step = (int)(value / 5.0f + 0.5f);
    return fabsf(value - 5.0f * step) < 0.51f ? step : -1;
}
static inline int size_from_step(int step) { return 50 + 10 * step; }
static inline int opacity_from_step(int step) { return 5 * step; }

// The title, script, and movie share this exact 24-bit snapshot. Size is
// the high byte, then style and palette index, then opacity. Valid values
// are positive and exactly representable even as single-precision numbers.
static inline int pack(Settings s) {
    return (s.size << 16) | (s.style << 12) | (s.color << 8) | s.opacity;
}
static inline Settings unpack(int n) {
    return (Settings){n >> 16, n & 255, (n >> 12) & 15, (n >> 8) & 15};
}
