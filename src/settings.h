#pragma once
#include <math.h>
typedef struct {
    int size;
    int opacity;
} Settings;
static inline Settings stock_settings(void) { return (Settings){100, 100}; }
static inline int valid_settings(Settings s) {
    return s.size >= 50 && s.size <= 250 && (s.size - 50) % 10 == 0 && s.opacity >= 0 &&
           s.opacity <= 100 && s.opacity % 5 == 0;
}
static inline int meter_step(float value) {
    if (!isfinite(value) || value < 0 || value > 100)
        return -1;
    int step = (int)(value / 5.0f + 0.5f);
    return fabsf(value - 5.0f * step) < 0.51f ? step : -1;
}
static inline int size_from_step(int step) { return 50 + 10 * step; }
static inline int opacity_from_step(int step) { return 5 * step; }
