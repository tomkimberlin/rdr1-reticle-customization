// Read the bounded decimal fields without scanf overflow or locale rules.
static int read_number(const char **cursor, const char *prefix, int *value) {
    const char *s = *cursor;
    size_t n = strlen(prefix);
    if (strncmp(s, prefix, n) != 0)
        return 0;
    s += n;
    if (*s < '0' || *s > '9')
        return 0;
    int x = 0;
    for (int i = 0; *s >= '0' && *s <= '9'; ++i) {
        if (i >= 3)
            return 0;
        x = x * 10 + (*s++ - '0');
    }
    *value = x;
    *cursor = s;
    return 1;
}
static int newline(const char **cursor) {
    const char *s = *cursor;
    if (*s == '\r')
        ++s;
    if (*s != '\n')
        return 0;
    *cursor = s + 1;
    return 1;
}
static Settings parse_settings(const char *buf, size_t n) {
    // Caller supplies exactly n file bytes, then one explicit NUL.
    Settings s = stock_settings();
    if (n < 9 || memcmp(buf, "[Reticle]", 9) != 0)
        return stock_settings();
    const char *cursor = buf + 9;
    if (!newline(&cursor) || !read_number(&cursor, "Size=", &s.size) || !newline(&cursor) ||
        !read_number(&cursor, "Opacity=", &s.opacity))
        return stock_settings();
    if (cursor != buf + n && !newline(&cursor))
        return stock_settings();
    // A complete v1 file implicitly selects the original dot and color.
    // Do not rewrite it on open. Reject partial or future layouts as a unit.
    if (cursor != buf + n) {
        if (!read_number(&cursor, "Style=", &s.style) || !newline(&cursor) ||
            !read_number(&cursor, "Color=", &s.color) ||
            (cursor != buf + n && !newline(&cursor)))
            return stock_settings();
    }
    if (cursor != buf + n) {
        if (!read_number(&cursor, "Thickness=", &s.thickness) || !newline(&cursor) ||
            !read_number(&cursor, "Outline=", &s.outline) ||
            (cursor != buf + n && !newline(&cursor)))
            return stock_settings();
    }
    if (cursor != buf + n && (!read_number(&cursor, "Gap=", &s.gap) ||
                              (cursor != buf + n && !newline(&cursor))))
        return stock_settings();
    return cursor == buf + n && valid_settings(s) ? s : stock_settings();
}
static Settings read_settings(void) {
    HANDLE f = CreateFileW(config, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING,
                           FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    // Only migrate from a real older file when this build has no choices yet.
    if (f == INVALID_HANDLE_VALUE && GetLastError() == ERROR_FILE_NOT_FOUND)
        f = CreateFileW(legacyConfig, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING,
                        FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (f == INVALID_HANDLE_VALUE)
        return stock_settings();
    char b[128] = {0};
    DWORD n = 0;
    BOOL ok = ReadFile(f, b, sizeof(b) - 1, &n, NULL);
    CloseHandle(f);
    if (!ok || n >= sizeof(b) - 1)
        return stock_settings();
    return parse_settings(b, n);
}
static int save_settings(Settings s) {
    if (!valid_settings(s))
        return 0;
    char b[96];
    // Keep the exact v1.1 file whenever the new controls are at defaults.
    int length = snprintf(b, sizeof(b), "[Reticle]\nSize=%d\nOpacity=%d\nStyle=%d\nColor=%d\n",
                          s.size, s.opacity, s.style, s.color);
    if (length < 1 || (size_t)length >= sizeof(b))
        return 0;
    if (s.thickness || !s.outline || s.gap != 2) {
        int extra = snprintf(b + length, sizeof(b) - length, "Thickness=%d\nOutline=%d\n",
                             s.thickness, s.outline);
        if (extra < 1 || (size_t)extra >= sizeof(b) - length)
            return 0;
        length += extra;
    }
    if (s.gap != 2) {
        int extra = snprintf(b + length, sizeof(b) - length, "Gap=%d\n", s.gap);
        if (extra < 1 || (size_t)extra >= sizeof(b) - length)
            return 0;
        length += extra;
    }
    // The save lock serializes use of tempConfig. Never follow, truncate,
    // replace or clean up someone else's file, even after an interrupted run.
    size_t last = 0;
    while (tempConfig[last])
        ++last;
    if (!last)
        return 0;
    HANDLE f = INVALID_HANDLE_VALUE;
    for (int i = 0; i < 10; ++i) {
        tempConfig[last - 1] = '0' + i;
        f = CreateFileW(tempConfig, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL,
                        NULL);
        if (f != INVALID_HANDLE_VALUE)
            break;
        DWORD error = GetLastError();
        if (error != ERROR_FILE_EXISTS && error != ERROR_ALREADY_EXISTS)
            return 0;
    }
    if (f == INVALID_HANDLE_VALUE)
        return 0;
    DWORD n = 0;
    BOOL ok = WriteFile(f, b, (DWORD)length, &n, NULL) && n == (DWORD)length && FlushFileBuffers(f);
    if (!CloseHandle(f))
        ok = 0;
    if (ok && MoveFileExW(tempConfig, config, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH))
        return 1;
    DeleteFileW(tempConfig);
    return 0;
}
