// Runs the shipped parser and atomic-write sequence against local files.
// Only Win32 filesystem primitives are adapted for this local test.
#include <fcntl.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "../src/settings.h"
typedef int HANDLE;
typedef int BOOL;
typedef unsigned long DWORD;
#define INVALID_HANDLE_VALUE (-1)
#define GENERIC_READ 1
#define GENERIC_WRITE 2
#define FILE_SHARE_READ 1
#define OPEN_EXISTING 1
#define CREATE_NEW 2
#define ERROR_FILE_EXISTS EEXIST
#define ERROR_ALREADY_EXISTS EEXIST
#define FILE_FLAG_OPEN_REPARSE_POINT 0
static DWORD GetLastError(void) { return (DWORD)errno; }
#define FILE_ATTRIBUTE_NORMAL 0
#define MOVEFILE_REPLACE_EXISTING 1
#define MOVEFILE_WRITE_THROUGH 2
#define ERROR_FILE_NOT_FOUND ENOENT
static const char *legacyConfig = "settings.ini";
static const char *config = "aiming.ini";
static char tempConfig[] = "aiming.tmp0";
static HANDLE CreateFileW(const char *name, int access, int share, void *sa, int creation,
                          int flags, void *templateFile) {
    (void)share;
    (void)sa;
    (void)flags;
    (void)templateFile;
    return open(name,
                access == GENERIC_READ ? O_RDONLY | O_NOFOLLOW
                                       : O_WRONLY | (creation == CREATE_NEW ? O_CREAT | O_EXCL : 0),
                0600);
}
static BOOL ReadFile(HANDLE f, void *b, DWORD len, DWORD *n, void *unused) {
    (void)unused;
    ssize_t got = read(f, b, len);
    if (got < 0)
        return 0;
    *n = (DWORD)got;
    return 1;
}
static BOOL WriteFile(HANDLE f, void *b, DWORD len, DWORD *n, void *unused) {
    (void)unused;
    ssize_t wrote = write(f, b, getenv("RETICLE_TEST_SHORT") ? len - 1 : len);
    if (wrote < 0)
        return 0;
    *n = (DWORD)wrote;
    return 1;
}
static int FlushFileBuffers(HANDLE f) {
    return !getenv("RETICLE_TEST_FAIL_FLUSH") && fsync(f) == 0;
}
static int CloseHandle(HANDLE f) { return close(f) == 0; }
static int MoveFileExW(const char *a, const char *b, int flags) {
    (void)flags;
    return !getenv("RETICLE_TEST_FAIL_RENAME") && rename(a, b) == 0;
}
static void DeleteFileW(const char *p) { unlink(p); }
#include "../src/prefs.h"
int main(int argc, char **argv) {
    if (argc != 9)
        return 2;
    Settings s = {atoi(argv[2]), atoi(argv[3]), atoi(argv[4]), atoi(argv[5]),
                  atoi(argv[6]), atoi(argv[7]), atoi(argv[8])};
    if (!valid_settings(s))
        return 2;
    if (!strcmp(argv[1], "save"))
        return save_settings(s) ? 0 : 1;
    Settings actual = read_settings();
    return pack(actual) == pack(s) ? 0 : 1;
}
