/* qm_helper.c - native helper for Anjian9 Python remake (Step16 list26).
 *
 * Why native: watchdog/DACL/debugger-check and the elf launcher do not
 * need a Python interpreter; a small native exe starts instantly, has
 * no interpreter footprint, and can watch the main process even if the
 * Python side is wedged. The script engine itself stays Python.
 *
 * Subcommands:
 *   qm_helper version
 *   qm_helper watchdog <parent_pid> <state_file> -- <relaunch cmd...>
 *       Wait for parent_pid to exit; if state_file still says
 *       "active": true and not "clean_exit": true, relaunch the cmd
 *       (max 3 restarts, then give up). Mirrors qm_shield.Watchdog.
 *   qm_helper dacl <pid>
 *       Apply DACL denying PROCESS_TERMINATE|PROCESS_VM_WRITE to
 *       Everyone on pid (admin/kernel can still terminate; honest).
 *   qm_helper check-debugger
 *       Print debugger_present=0/1; exit 1 if present, else 0.
 *       Hint only (user-mode check can be bypassed; disclosed).
 *   qm_helper dacl-remove <pid>
 *       Clear DACL on pid (NULL DACL = default allow, not an exact
 *       restore of the original DACL). Prints dacl_result=<code>.
 *   Watchdog heartbeat: while waiting it rewrites
 *       <state_file>.heartbeat every second with
 *       pid/restarts/debugger_present/tick so the main process can
 *       tell a live watchdog from a dead one. User-mode only; no
 *       kernel hiding/anti-detection (list39-D boundary).
 *   qm_helper elf-launch [dir]
 *       Elf launcher: in dir (default: exe dir) find qm_runner.py and
 *       launch it with pythonw/python/py launcher; no PyInstaller
 *       bundle needed, but Python must be installed (disclosed).
 *
 * Build (Windows): build_native.bat (MSVC cl or zig cc or MinGW).
 * Cross-build (Linux): zig cc -target x86_64-windows-gnu -O2 -s
 *   -o qm_helper.exe qm_helper.c -ladvapi32
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <aclapi.h>
#include <sddl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static int file_contains(const char *path, const char *needle) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    char buf[65536];
    size_t n = fread(buf, 1, sizeof(buf) - 1, f);
    fclose(f);
    buf[n] = 0;
    return strstr(buf, needle) != NULL;
}

static int state_active(const char *path) {
    /* shield_state.json written by qm_shield.save_state (json.dump):
       "active": true / "clean_exit": true with a space after colon. */
    if (file_contains(path, "\"clean_exit\": true")) return 0;
    return file_contains(path, "\"active\": true");
}

static void write_heartbeat(const char *state, DWORD pid, int restarts) {
    char path[1024];
    snprintf(path, sizeof(path), "%s.heartbeat", state);
    FILE *f = fopen(path, "wb");
    if (!f) return;
    fprintf(f, "pid=%lu\nrestarts=%d\ndebugger_present=%d\n"
               "tick=%llu\ntime=%lld\n",
            (unsigned long)pid, restarts,
            IsDebuggerPresent() ? 1 : 0,
            (unsigned long long)GetTickCount64(),
            (long long)time(NULL));
    fclose(f);
}

static int cmd_watchdog(int argc, char **argv) {
    if (argc < 6) { fprintf(stderr, "usage: watchdog <pid> <state> -- <cmd...>\n"); return 2; }
    DWORD pid = (DWORD)strtoul(argv[2], NULL, 10);
    const char *state = argv[3];
    int i = 4;
    if (strcmp(argv[i], "--") == 0) i++;
    if (i >= argc) return 2;
    /* Build command line from argv[i..] with quoting. */
    char cmd[8192]; cmd[0] = 0;
    for (int j = i; j < argc; j++) {
        if (j > i) strcat(cmd, " ");
        strcat(cmd, "\""); strcat(cmd, argv[j]); strcat(cmd, "\"");
    }
    int restarts = 0;
    for (;;) {
        HANDLE h = OpenProcess(SYNCHRONIZE, FALSE, pid);
        if (h) {
            /* Poll with heartbeat instead of INFINITE wait so the
               main process can verify the watchdog is alive. */
            while (WaitForSingleObject(h, 1000) == WAIT_TIMEOUT)
                write_heartbeat(state, pid, restarts);
            CloseHandle(h);
        }
        write_heartbeat(state, pid, restarts);
        Sleep(500);
        if (!state_active(state)) return 0;      /* clean exit / off */
        if (++restarts > 3) return 1;            /* restart limit */
        STARTUPINFOA si; PROCESS_INFORMATION pi;
        memset(&si, 0, sizeof(si)); si.cb = sizeof(si);
        memset(&pi, 0, sizeof(pi));
        char env_state[1024];
        snprintf(env_state, sizeof(env_state), "%s", state);
        SetEnvironmentVariableA("QM_SHIELD_RESTORE", env_state);
        if (!CreateProcessA(NULL, cmd, NULL, NULL, FALSE,
                            CREATE_NEW_PROCESS_GROUP, NULL, NULL, &si, &pi))
            return 1;
        pid = pi.dwProcessId;
        CloseHandle(pi.hThread);
        /* keep pi.hProcess open via pid wait next loop */
        CloseHandle(pi.hProcess);
    }
}

static int cmd_dacl(int argc, char **argv) {
    if (argc < 3) return 2;
    DWORD pid = (DWORD)strtoul(argv[2], NULL, 10);
    HANDLE h = OpenProcess(WRITE_DAC | READ_CONTROL, FALSE, pid);
    if (!h) { DWORD e = GetLastError();
              fprintf(stderr, "dacl_result=%lu stage=OpenProcess\n", e);
              return 1; }
    PSID sid = NULL;
    if (!ConvertStringSidToSidA("S-1-1-0", &sid)) {
        fprintf(stderr, "dacl_result=%lu stage=ConvertStringSidToSid\n",
                GetLastError());
        CloseHandle(h); return 1;
    }
    DWORD acl_size = sizeof(ACL) + sizeof(ACCESS_DENIED_ACE) + GetLengthSid(sid);
    PACL acl = (PACL)malloc(acl_size);
    if (!acl || !InitializeAcl(acl, acl_size, ACL_REVISION) ||
        !AddAccessDeniedAceEx(acl, ACL_REVISION, 0,
                              PROCESS_TERMINATE | PROCESS_VM_WRITE,
                              sid)) {
        fprintf(stderr, "dacl_result=%lu stage=BuildAcl\n",
                GetLastError());
        free(acl); LocalFree(sid); CloseHandle(h); return 1;
    }
    DWORD err = SetSecurityInfo(h, SE_KERNEL_OBJECT,
                                DACL_SECURITY_INFORMATION,
                                NULL, NULL, acl, NULL);
    free(acl); LocalFree(sid); CloseHandle(h);
    if (err) { fprintf(stderr, "dacl_result=%lu stage=SetSecurityInfo\n",
                       err); return 1; }
    printf("dacl_result=0 DACL applied to pid %lu "
           "(admin/kernel can still terminate)\n", pid);
    return 0;
}

static int cmd_dacl_remove(int argc, char **argv) {
    if (argc < 3) return 2;
    DWORD pid = (DWORD)strtoul(argv[2], NULL, 10);
    HANDLE h = OpenProcess(WRITE_DAC | READ_CONTROL, FALSE, pid);
    if (!h) { fprintf(stderr, "dacl_result=%lu stage=OpenProcess\n",
                      GetLastError()); return 1; }
    DWORD err = SetSecurityInfo(h, SE_KERNEL_OBJECT,
                                DACL_SECURITY_INFORMATION,
                                NULL, NULL, NULL, NULL);
    CloseHandle(h);
    if (err) { fprintf(stderr, "dacl_result=%lu stage=SetSecurityInfo\n",
                       err); return 1; }
    printf("dacl_result=0 DACL cleared on pid %lu "
           "(NULL DACL, not exact original restore)\n", pid);
    return 0;
}

static int cmd_elf_launch(int argc, char **argv) {
    char dir[MAX_PATH];
    if (argc >= 3) {
        snprintf(dir, sizeof(dir), "%s", argv[2]);
    } else {
        GetModuleFileNameA(NULL, dir, MAX_PATH);
        char *slash = strrchr(dir, '\\');
        if (slash) *slash = 0;
    }
    char runner[MAX_PATH];
    snprintf(runner, sizeof(runner), "%s\\qm_runner.py", dir);
    if (GetFileAttributesA(runner) == INVALID_FILE_ATTRIBUTES) {
        fprintf(stderr, "qm_runner.py not found in %s\n", dir);
        return 1;
    }
    const char *pys[] = {"pythonw.exe", "python.exe", "py.exe", NULL};
    for (int i = 0; pys[i]; i++) {
        char cmd[8192];
        snprintf(cmd, sizeof(cmd), "\"%s\" \"%s\"", pys[i], runner);
        STARTUPINFOA si; PROCESS_INFORMATION pi;
        memset(&si, 0, sizeof(si)); si.cb = sizeof(si);
        memset(&pi, 0, sizeof(pi));
        if (CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0,
                           NULL, dir, &si, &pi)) {
            CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
            return 0;
        }
    }
    fprintf(stderr, "Python not found in PATH (elf launcher needs Python)\n");
    return 1;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        printf("qm_helper (Anjian9 native helper, Step16)\n"
               "  version | watchdog <pid> <state> -- <cmd...>\n"
               "  dacl <pid> | dacl-remove <pid> | check-debugger | elf-launch [dir]\n");
        return 0;
    }
    if (!strcmp(argv[1], "version")) { printf("qm_helper 1.0 (Step16 list26)\n"); return 0; }
    if (!strcmp(argv[1], "watchdog")) return cmd_watchdog(argc, argv);
    if (!strcmp(argv[1], "dacl")) return cmd_dacl(argc, argv);
    if (!strcmp(argv[1], "dacl-remove")) return cmd_dacl_remove(argc, argv);
    if (!strcmp(argv[1], "check-debugger")) {
        int present = IsDebuggerPresent() ? 1 : 0;
        printf("debugger_present=%d\n", present);
        return present ? 1 : 0;
    }
    if (!strcmp(argv[1], "elf-launch")) return cmd_elf_launch(argc, argv);
    fprintf(stderr, "unknown subcommand: %s\n", argv[1]);
    return 2;
}
