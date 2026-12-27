// qm_diag.cpp - QM9 全工具診斷 exe（清單51，復刻追加工具）
//
// 雙擊 qm_diag.exe 一鍵測試整個工具：原生檢查（系統/檔案/native
// 元件啟動/熱鍵/截圖/托盤/神盾模組偵測）＋以子程序呼叫
// QM9_診斷.py --child 執行 Python 引擎/邏輯冒煙，合併成
// QM9_診斷報告.txt（UTF-8），繁體中文主控台輸出。
// 缺 Python 時明確報告「引擎冒煙未測」，原生項目照測。
//
// 安全：不真按鍵到其他視窗、不改系統設定、不連網、不執行原版
// 檔案。只執行本復刻自製 helper/bridge/runner（逾時保護、測完
// 關閉）；DACL 只套診斷程序自己並立即移除；熱鍵註冊後立即解除；
// 托盤圖示加入後立即刪除。
//
// Build (Windows): native/build_native.bat
// Cross-build (Linux): zig c++ -target x86_64-windows-gnu -O2 -s
//   -DUNICODE -D_UNICODE -o ../qm_diag.exe qm_diag.cpp
//   -luser32 -lgdi32 -lshell32 -ladvapi32
#define WIN32_LEAN_AND_MEAN
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <shellapi.h>
#include <shlobj.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <set>

static std::wstring g_root;      // 專案根目錄
static std::string g_report;     // UTF-8 報告全文
static int g_pass = 0, g_fail = 0, g_warn = 0, g_skip = 0;
static std::vector<std::string> g_failures;

static std::string narrow(const std::wstring& w) {
    if (w.empty()) return "";
    int n = WideCharToMultiByte(CP_UTF8, 0, w.c_str(), -1, nullptr, 0,
                                nullptr, nullptr);
    if (n <= 0) return "";
    std::string s(n - 1, 0);
    WideCharToMultiByte(CP_UTF8, 0, w.c_str(), -1, &s[0], n, nullptr,
                        nullptr);
    return s;
}
static std::wstring widen(const std::string& s) {
    if (s.empty()) return L"";
    int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), -1, nullptr, 0);
    if (n <= 0) return L"";
    std::wstring w(n - 1, 0);
    MultiByteToWideChar(CP_UTF8, 0, s.c_str(), -1, &w[0], n);
    return w;
}
static void gui_post_line(const std::string& line);
static void emit(const std::string& line) {
    gui_post_line(line);
    g_report += line + "\n";
    HANDLE out = GetStdHandle(STD_OUTPUT_HANDLE);
    DWORD written = 0;
    std::string text = line + "\n";
    WriteFile(out, text.c_str(), (DWORD)text.size(), &written, nullptr);
}
static void section(const char* title) {
    emit("");
    emit(std::string("== ") + title + " ==");
}
// status: 0 PASS, 1 FAIL, 2 警告, 3 跳過
static void report(int status, const std::string& name,
                   const std::string& detail = "") {
    const char* tag = status == 0 ? "PASS" : status == 1 ? "FAIL"
                      : status == 2 ? "警告" : "跳過";
    if (status == 0) g_pass++;
    else if (status == 1) { g_fail++; g_failures.push_back(name + "：" + detail); }
    else if (status == 2) g_warn++;
    else g_skip++;
    emit(std::string("[") + tag + "] " + name +
         (detail.empty() ? "" : "：" + detail));
}
static std::wstring join(const std::wstring& a, const std::wstring& b) {
    if (a.empty()) return b;
    return a + (a.back() == L'\\' ? L"" : L"\\") + b;
}
static bool file_exists(const std::wstring& p) {
    DWORD a = GetFileAttributesW(p.c_str());
    return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}
static long long file_size(const std::wstring& p) {
    WIN32_FILE_ATTRIBUTE_DATA d;
    if (!GetFileAttributesExW(p.c_str(), GetFileExInfoStandard, &d))
        return -1;
    return ((long long)d.nFileSizeHigh << 32) | d.nFileSizeLow;
}
static std::wstring native_file(const wchar_t* name) {
    std::wstring a = join(join(g_root, L"native"), name);
    if (file_exists(a)) return a;
    std::wstring b = join(g_root, name);
    return file_exists(b) ? b : a;
}
static std::string pe_arch(const std::wstring& p) {
    FILE* f = _wfopen(p.c_str(), L"rb");
    if (!f) return "";
    unsigned char buf[4096];
    size_t n = fread(buf, 1, sizeof(buf), f);
    fclose(f);
    if (n < 0x40 || buf[0] != 'M' || buf[1] != 'Z') return "";
    DWORD off = *(DWORD*)(buf + 0x3C);
    if (off + 6 > n || memcmp(buf + off, "PE\0\0", 4)) return "";
    WORD machine = *(WORD*)(buf + off + 4);
    if (machine == 0x8664) return "x64";
    if (machine == 0x14C) return "x86";
    if (machine == 0xAA64) return "ARM64";
    char tmp[16];
    snprintf(tmp, sizeof(tmp), "0x%04X", machine);
    return tmp;
}
static int count_files(const std::wstring& dir, const wchar_t* pattern,
                       bool recursive, int* enabled1 = nullptr) {
    int count = 0;
    WIN32_FIND_DATAW fd;
    HANDLE h = FindFirstFileW(join(dir, pattern).c_str(), &fd);
    if (h != INVALID_HANDLE_VALUE) {
        do {
            if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) {
                count++;
                if (enabled1) {
                    FILE* f = _wfopen(join(dir, fd.cFileName).c_str(), L"rb");
                    if (f) {
                        std::string text;
                        char buf[8192];
                        size_t n;
                        while ((n = fread(buf, 1, sizeof(buf), f)) > 0)
                            text.append(buf, n);
                        fclose(f);
                        if (text.find("\nEnable=1") != std::string::npos ||
                            text.rfind("Enable=1", 0) == 0)
                            (*enabled1)++;
                    }
                }
            }
        } while (FindNextFileW(h, &fd));
        FindClose(h);
    }
    if (recursive) {
        h = FindFirstFileW(join(dir, L"*").c_str(), &fd);
        if (h != INVALID_HANDLE_VALUE) {
            do {
                if ((fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) &&
                    wcscmp(fd.cFileName, L".") && wcscmp(fd.cFileName, L".."))
                    count += count_files(join(dir, fd.cFileName), pattern,
                                         true, enabled1);
            } while (FindNextFileW(h, &fd));
            FindClose(h);
        }
    }
    return count;
}

// 子程序（逾時保護、擷取 stdout+stderr）：回結束碼，-1=啟動失敗，-2=逾時
static int run_capture(const std::wstring& cmdline, DWORD timeout_ms,
                       std::string& output,
                       const std::string& input = "") {
    SECURITY_ATTRIBUTES sa = {sizeof(sa), nullptr, TRUE};
    HANDLE rd = nullptr, wr = nullptr, in_rd = nullptr, in_wr = nullptr;
    if (!CreatePipe(&rd, &wr, &sa, 0)) return -1;
    SetHandleInformation(rd, HANDLE_FLAG_INHERIT, 0);
    if (!input.empty()) {
        CreatePipe(&in_rd, &in_wr, &sa, 0);
        SetHandleInformation(in_wr, HANDLE_FLAG_INHERIT, 0);
    }
    STARTUPINFOW si = {};
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdOutput = wr;
    si.hStdError = wr;
    si.hStdInput = in_rd ? in_rd : GetStdHandle(STD_INPUT_HANDLE);
    PROCESS_INFORMATION pi = {};
    std::wstring cmd = cmdline;
    BOOL ok = CreateProcessW(nullptr, &cmd[0], nullptr, nullptr, TRUE,
                             CREATE_NO_WINDOW, nullptr, g_root.c_str(),
                             &si, &pi);
    CloseHandle(wr);
    if (in_rd) CloseHandle(in_rd);
    if (!ok) {
        CloseHandle(rd);
        if (in_wr) CloseHandle(in_wr);
        return -1;
    }
    if (in_wr) {
        DWORD written = 0;
        WriteFile(in_wr, input.c_str(), (DWORD)input.size(), &written,
                  nullptr);
        CloseHandle(in_wr);
    }
    output.clear();
    DWORD start = GetTickCount();
    bool timed_out = false;
    for (;;) {
        DWORD avail = 0;
        if (PeekNamedPipe(rd, nullptr, 0, nullptr, &avail, nullptr) &&
            avail) {
            char buf[8192];
            DWORD got = 0;
            if (ReadFile(rd, buf, sizeof(buf), &got, nullptr) && got)
                output.append(buf, got);
            continue;
        }
        if (WaitForSingleObject(pi.hProcess, 50) == WAIT_OBJECT_0) {
            char buf[8192];
            DWORD got = 0;
            while (ReadFile(rd, buf, sizeof(buf), &got, nullptr) && got)
                output.append(buf, got);
            break;
        }
        if (GetTickCount() - start > timeout_ms) {
            timed_out = true;
            TerminateProcess(pi.hProcess, 1);
            WaitForSingleObject(pi.hProcess, 3000);
            break;
        }
    }
    DWORD code = 1;
    GetExitCodeProcess(pi.hProcess, &code);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    CloseHandle(rd);
    return timed_out ? -2 : (int)code;
}
static std::string trim(const std::string& s) {
    size_t a = s.find_first_not_of(" \t\r\n");
    if (a == std::string::npos) return "";
    size_t b = s.find_last_not_of(" \t\r\n");
    return s.substr(a, b - a + 1);
}

// ---------------------------------------------------------------- 檢查
static void sec_env() {
    section("系統環境（原生 exe）");
    typedef LONG(WINAPI * RtlGetVersionFn)(OSVERSIONINFOW*);
    HMODULE ntdll = GetModuleHandleW(L"ntdll.dll");
    OSVERSIONINFOW vi = {};
    vi.dwOSVersionInfoSize = sizeof(vi);
    RtlGetVersionFn fn = ntdll ? (RtlGetVersionFn)GetProcAddress(
                                     ntdll, "RtlGetVersion")
                               : nullptr;
    if (fn && fn(&vi) == 0) {
        char buf[128];
        snprintf(buf, sizeof(buf), "Windows %lu.%lu build %lu",
                 vi.dwMajorVersion, vi.dwMinorVersion, vi.dwBuildNumber);
        report(0, "作業系統", buf);
    } else {
        report(2, "作業系統", "版本讀取失敗");
    }
    SYSTEM_INFO si;
    GetNativeSystemInfo(&si);
    report(0, "架構", si.wProcessorArchitecture == 9 ? "x64"
                      : si.wProcessorArchitecture == 0 ? "x86" : "其他");
    report(IsUserAnAdmin() ? 0 : 2, "管理員身分",
           IsUserAnAdmin() ? "是" : "否（神盾 DACL/背景功能可能受限）");
    UINT dpi = 0;
    typedef UINT(WINAPI * GetDpiForSystemFn)();
    GetDpiForSystemFn dpi_fn = (GetDpiForSystemFn)GetProcAddress(
        GetModuleHandleW(L"user32.dll"), "GetDpiForSystem");
    if (dpi_fn) dpi = dpi_fn();
    UINT cp = GetACP();
    char buf[160];
    snprintf(buf, sizeof(buf), "DPI %u、ANSI 碼頁 %u", dpi, cp);
    report(cp == 950 ? 0 : 2, "DPI 與碼頁",
           std::string(buf) + (cp == 950 ? "" : "（非繁中 950，中文路徑/ini 可能亂碼）"));
    POINT pt = {};
    GetCursorPos(&pt);
    snprintf(buf, sizeof(buf), "螢幕 %dx%d、游標 (%ld,%ld)",
             GetSystemMetrics(SM_CXSCREEN), GetSystemMetrics(SM_CYSCREEN),
             pt.x, pt.y);
    report(0, "螢幕與游標（唯讀）", buf);
    std::wstring probe = join(g_root, L".qm9_diag_probe");
    FILE* f = _wfopen(probe.c_str(), L"wb");
    if (f) {
        fputs("ok", f);
        fclose(f);
        DeleteFileW(probe.c_str());
        report(0, "專案目錄可寫");
    } else {
        report(1, "專案目錄可寫", "無法建立探測檔");
    }
}

static void sec_files() {
    section("專案檔案（原生 exe）");
    const wchar_t* need[] = {L"按鍵精靈9.py", L"qm_engine.py",
                             L"qm_editor.py", L"qm_designer.py",
                             L"qm_runner.py", L"qm_shield.py",
                             L"qm_plugins.py", L"qm_script.py",
                             L"QM9_診斷.py", L"app.ico", L"README.md"};
    for (auto name : need) {
        std::wstring p = join(g_root, name);
        if (file_exists(p)) {
            char buf[64];
            snprintf(buf, sizeof(buf), "%lld B", file_size(p));
            report(0, "檔案 " + narrow(name), buf);
        } else {
            report(1, "檔案 " + narrow(name), "不存在");
        }
    }
    struct Native { const wchar_t* name; const char* arch; };
    Native natives[] = {{L"qm_diag.exe", "x64"}, {L"qm_helper.exe", "x64"},
                        {L"qm_elf_runner.exe", "x64"},
                        {L"qm_com_bridge32.exe", "x86"},
                        {L"qm_native.dll", "x64"}};
    for (auto& n : natives) {
        std::wstring p = native_file(n.name);
        if (!file_exists(p)) {
            report(2, "native " + narrow(n.name),
                   "不存在（原生功能退回 Python 或不可用）");
            continue;
        }
        std::string arch = pe_arch(p);
        char buf[96];
        snprintf(buf, sizeof(buf), "%lld B %s", file_size(p), arch.c_str());
        report(arch == n.arch ? 0 : 1, "native " + narrow(n.name),
               std::string(buf) +
                   (arch == n.arch ? "" : "，預期 " + std::string(n.arch)));
    }
    int images = count_files(join(g_root, L"image"), L"*", false);
    report(images == 127 ? 0 : 2, "image 數量",
           std::to_string(images) + " 檔" + (images == 127 ? "" : "，預期 127"));
    int libs = count_files(join(g_root, L"lib"), L"*.qml", false);
    report(libs == 11 ? 0 : 2, "lib 數量",
           std::to_string(libs) + " 檔" + (libs == 11 ? "" : "，預期 11"));
    int enabled = 0;
    int examples = count_files(join(g_root, L"QMScript"), L"*.Q", true,
                               &enabled);
    report(examples == 61 && enabled == 0 ? 0 : 2, "範例腳本數量與 Enable",
           std::to_string(examples) + " 支，Enable=1 共 " +
               std::to_string(enabled) + " 支（預設應 61 支全 0）");
    std::wstring ini = join(g_root, L"qmacro.ini");
    report(0, "qmacro.ini",
           file_exists(ini)
               ? std::to_string(file_size(ini)) + " B（內容見 Python 段）"
               : "不存在（沒改設定不產生，正常）");
}

static void sec_native_run() {
    section("原生元件啟動（自製元件，逾時保護）");
    std::wstring helper = native_file(L"qm_helper.exe");
    std::string out;
    if (!file_exists(helper)) {
        report(2, "helper 啟動（version）", "qm_helper.exe 不存在");
    } else {
        int code = run_capture(L"\"" + helper + L"\" version", 5000, out);
        report(code == 0 && out.find("qm_helper") != std::string::npos
                   ? 0 : 1,
               "helper 啟動（version）",
               code == -2 ? "逾時" : trim(out));
        code = run_capture(L"\"" + helper + L"\" check-debugger", 5000, out);
        report(out.find("debugger_present=") != std::string::npos ? 0 : 1,
               "helper 偵錯器偵測",
               trim(out) + "（結束碼 " + std::to_string(code) + "）");
        std::wstring pid = std::to_wstring(GetCurrentProcessId());
        int c1 = run_capture(L"\"" + helper + L"\" dacl " + pid, 5000, out);
        std::string applied = trim(out);
        int c2 = run_capture(L"\"" + helper + L"\" dacl-remove " + pid,
                             5000, out);
        if (c1 != 0)
            report(2, "helper DACL 結果碼（自身程序）",
                   "套用失敗（可能需管理員）：" + applied +
                       "；移除：" + trim(out));
        else
            report(c2 == 0 ? 0 : 1, "helper DACL 結果碼（自身程序）",
                   "套用/移除皆成功：" + applied);
        // watchdog 心跳：state 為 clean_exit，watch 父程序（本診斷）
        wchar_t tmp[MAX_PATH];
        GetTempPathW(MAX_PATH, tmp);
        std::wstring state = join(tmp, L"qm9_diag_state.json");
        FILE* f = _wfopen(state.c_str(), L"wb");
        if (f) {
            fputs("{\"active\": false, \"clean_exit\": true}", f);
            fclose(f);
        }
        DeleteFileW((state + L".heartbeat").c_str());
        STARTUPINFOW si = {};
        si.cb = sizeof(si);
        PROCESS_INFORMATION pi = {};
        std::wstring cmd = L"\"" + helper + L"\" watchdog " + pid +
                           L" \"" + state + L"\" -- cmd.exe /c exit";
        if (CreateProcessW(nullptr, &cmd[0], nullptr, nullptr, FALSE,
                           CREATE_NO_WINDOW, nullptr, g_root.c_str(), &si,
                           &pi)) {
            std::string content;
            DWORD start = GetTickCount();
            while (GetTickCount() - start < 6000) {
                FILE* hf = _wfopen((state + L".heartbeat").c_str(), L"rb");
                if (hf) {
                    char buf[1024];
                    size_t n = fread(buf, 1, sizeof(buf) - 1, hf);
                    buf[n] = 0;
                    content = buf;
                    fclose(hf);
                    if (content.find("tick=") != std::string::npos) break;
                }
                Sleep(200);
            }
            TerminateProcess(pi.hProcess, 0);
            WaitForSingleObject(pi.hProcess, 3000);
            CloseHandle(pi.hThread);
            CloseHandle(pi.hProcess);
            report(content.find("tick=") != std::string::npos ? 0 : 1,
                   "helper watchdog 心跳",
                   content.empty() ? "心跳檔未產生" : trim(content));
        } else {
            report(1, "helper watchdog 心跳", "watchdog 啟動失敗");
        }
        DeleteFileW(state.c_str());
        DeleteFileW((state + L".heartbeat").c_str());
    }

    std::wstring bridge = native_file(L"qm_com_bridge32.exe");
    if (!file_exists(bridge)) {
        report(2, "COM 橋接啟動測試", "qm_com_bridge32.exe 不存在");
    } else {
        int code = run_capture(L"\"" + bridge + L"\"", 8000, out,
                               "CREATE\tQM9Diag.NoSuchObject\nQUIT\n");
        report(out.find("ERR") != std::string::npos ? 0 : 1,
               "COM 橋接啟動測試",
               out.find("ERR") != std::string::npos
                   ? "橋接啟動並正確回報未註冊元件（ERR）"
                   : "回應異常（碼 " + std::to_string(code) + "）：" +
                         trim(out).substr(0, 200));
    }

    std::wstring dll_path = native_file(L"qm_native.dll");
    HMODULE dll = file_exists(dll_path) ? LoadLibraryW(dll_path.c_str())
                                        : nullptr;
    if (!dll) {
        report(2, "qm_native.dll 載入與找色",
               "載入失敗（退回 Python 找圖找色）");
    } else {
        typedef int (*VersionFn)();
        typedef int (*FindColorFn)(const unsigned char*, int, int, int, int,
                                   int, int, int, int, int, int, int,
                                   int*, int*);
        VersionFn ver = (VersionFn)GetProcAddress(dll, "qm_native_version");
        FindColorFn find = (FindColorFn)GetProcAddress(dll, "qm_find_color");
        unsigned char px[10 * 10 * 3] = {};
        int i = (5 * 10 + 3) * 3;
        px[i] = 0; px[i + 1] = 0; px[i + 2] = 255;  // BGR 紅
        int ox = -1, oy = -1, ok = 0;
        if (find)
            ok = find(px, 10, 10, 0, 0, 9, 9, 0, 0, 255, 0, 0, &ox, &oy);
        char buf[128];
        snprintf(buf, sizeof(buf), "版本 %d，原生找色 (%d,%d)",
                 ver ? ver() : -1, ox, oy);
        report(ver && find && ok && ox == 3 && oy == 5 ? 0 : 1,
               "qm_native.dll 載入與找色", buf);
        FreeLibrary(dll);
    }
}

struct EnumCtx { DWORD pid; HWND hwnd; std::wstring title; };
static BOOL CALLBACK enum_cb(HWND hwnd, LPARAM lp) {
    EnumCtx* ctx = (EnumCtx*)lp;
    DWORD pid = 0;
    GetWindowThreadProcessId(hwnd, &pid);
    if (pid == ctx->pid && IsWindowVisible(hwnd)) {
        wchar_t buf[256] = {};
        GetWindowTextW(hwnd, buf, 256);
        if (buf[0]) {
            ctx->hwnd = hwnd;
            ctx->title = buf;
            return FALSE;
        }
    }
    return TRUE;
}
static BOOL CALLBACK child_cb(HWND hwnd, LPARAM lp) {
    auto* classes = (std::vector<std::wstring>*)lp;
    wchar_t buf[128] = {};
    GetClassNameW(hwnd, buf, 128);
    classes->push_back(buf);
    return TRUE;
}
static void sec_elf() {
    section("小精靈原生 runner（原生 exe）");
    std::wstring runner = native_file(L"qm_elf_runner.exe");
    if (!file_exists(runner)) {
        report(2, "原生 runner 啟動與標題", "qm_elf_runner.exe 不存在");
        return;
    }
    wchar_t tmp[MAX_PATH];
    GetTempPathW(MAX_PATH, tmp);
    std::wstring dir = join(tmp, L"qm9_diag_elf");
    CreateDirectoryW(dir.c_str(), nullptr);
    FILE* f = _wfopen(join(dir, L"小精靈.ini").c_str(), L"wb");
    if (f) {
        fputs("[Elf]\nshield_ask=0\nshield_default=0\n"
              "auto_run_enabled=0\n", f);
        fclose(f);
    }
    STARTUPINFOW si = {};
    si.cb = sizeof(si);
    PROCESS_INFORMATION pi = {};
    std::wstring cmd = L"\"" + runner + L"\" \"" + dir + L"\"";
    if (!CreateProcessW(nullptr, &cmd[0], nullptr, nullptr, FALSE, 0,
                        nullptr, dir.c_str(), &si, &pi)) {
        report(1, "原生 runner 啟動與標題", "啟動失敗，錯誤碼 " +
                   std::to_string(GetLastError()));
        return;
    }
    EnumCtx ctx = {pi.dwProcessId, nullptr, L""};
    DWORD start = GetTickCount();
    while (GetTickCount() - start < 8000 && !ctx.hwnd) {
        EnumWindows(enum_cb, (LPARAM)&ctx);
        if (!ctx.hwnd) {
            if (WaitForSingleObject(pi.hProcess, 0) == WAIT_OBJECT_0)
                break;
            Sleep(200);
        }
    }
    if (!ctx.hwnd) {
        TerminateProcess(pi.hProcess, 1);
        WaitForSingleObject(pi.hProcess, 3000);
        report(1, "原生 runner 啟動與標題", "8 秒內未找到視窗");
    } else {
        std::vector<std::wstring> classes;
        EnumChildWindows(ctx.hwnd, child_cb, (LPARAM)&classes);
        bool has_list = false;
        for (auto& c : classes)
            if (c == L"SysListView32") has_list = true;
        PostMessageW(ctx.hwnd, WM_CLOSE, 0, 0);
        bool closed = WaitForSingleObject(pi.hProcess, 5000) == WAIT_OBJECT_0;
        if (!closed) {
            TerminateProcess(pi.hProcess, 1);
            WaitForSingleObject(pi.hProcess, 3000);
        }
        std::string title = narrow(ctx.title);
        if (title.find("按鍵小精靈") == std::string::npos)
            report(1, "原生 runner 啟動與標題", "視窗標題「" + title + "」異常");
        else if (!has_list)
            report(2, "原生 runner 啟動與標題",
                   "標題正確「" + title + "」，但未找到清單控件");
        else if (!closed)
            report(2, "原生 runner 啟動與標題",
                   "標題「" + title + "」含清單控件，但關閉逾時已強制終止");
        else
            report(0, "原生 runner 啟動與標題",
                   "runner 啟動、標題「" + title + "」、含清單控件、正常關閉");
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    DeleteFileW(join(dir, L"小精靈.ini").c_str());
    RemoveDirectoryW(dir.c_str());
}

static void sec_windows() {
    section("Windows 真機項目（原生 exe，唯讀/自身程序）");
    // 神盾外置模組偵測（只偵測不執行）
    const wchar_t* cands[] = {L"ShieldModule.dat",
                              L"qmacro\\shield\\ShieldModule.dat",
                              L"shield\\ShieldModule.dat"};
    std::wstring found;
    for (auto c : cands)
        if (file_exists(join(g_root, c))) { found = join(g_root, c); break; }
    if (found.empty())
        report(2, "神盾外置模組偵測",
               "未偵測到（完整神盾功能需自備按鍵精靈原版 "
               "ShieldModule.dat 放程式目錄/shield/qmacro\\shield，"
               "本專案不隨包提供原版檔案；不放檔案時神盾為用戶態"
               "降級保護 watchdog/DACL/隨機標題/偵錯器偵測）");
    else
        report(0, "神盾外置模組偵測",
               narrow(found) + "（" + std::to_string(file_size(found)) +
                   " B，僅偵測驗證結構、不載入原版驅動，"
                   "完整運行不保證）");
    // 熱鍵：Ctrl+Alt+Shift+F24 註冊後立即解除
    if (RegisterHotKey(nullptr, 0x51D1,
                       MOD_CONTROL | MOD_ALT | MOD_SHIFT | MOD_NOREPEAT,
                       0x87)) {
        UnregisterHotKey(nullptr, 0x51D1);
        report(0, "熱鍵註冊測試", "RegisterHotKey 成功並已解除");
    } else {
        report(2, "熱鍵註冊測試", "RegisterHotKey 失敗，錯誤碼 " +
                   std::to_string(GetLastError()) + "（可能被其他程式占用）");
    }
    // 截圖擷取 64x64（唯讀）
    HDC screen = GetDC(nullptr);
    HDC mem = CreateCompatibleDC(screen);
    HBITMAP bmp = CreateCompatibleBitmap(screen, 64, 64);
    if (screen && mem && bmp) {
        HGDIOBJ old = SelectObject(mem, bmp);
        BitBlt(mem, 0, 0, 64, 64, screen, 0, 0, SRCCOPY);
        BITMAPINFOHEADER bi = {};
        bi.biSize = sizeof(bi);
        bi.biWidth = 64;
        bi.biHeight = -64;
        bi.biPlanes = 1;
        bi.biBitCount = 32;
        std::vector<unsigned char> buf(64 * 64 * 4);
        GetDIBits(mem, bmp, 0, 64, buf.data(), (BITMAPINFO*)&bi,
                  DIB_RGB_COLORS);
        std::set<unsigned int> colors;
        for (size_t i = 0; i + 3 < buf.size(); i += 4)
            colors.insert((buf[i] << 16) | (buf[i + 1] << 8) | buf[i + 2]);
        report(0, "截圖擷取測試",
               "螢幕擷取 64x64 成功，唯一色 " + std::to_string(colors.size()));
        SelectObject(mem, old);
    } else {
        report(1, "截圖擷取測試", "建立擷取 DC 失敗");
    }
    if (bmp) DeleteObject(bmp);
    if (mem) DeleteDC(mem);
    if (screen) ReleaseDC(nullptr, screen);
    // 前景視窗
    HWND fg = GetForegroundWindow();
    wchar_t title[256] = {};
    if (fg) GetWindowTextW(fg, title, 256);
    report(0, "前景視窗讀取",
           "hwnd=" + std::to_string((long long)(INT_PTR)fg) + " 標題「" +
               narrow(title).substr(0, 60) + "」");
    // 托盤：加入後立即刪除
    if (!FindWindowW(L"Shell_TrayWnd", nullptr)) {
        report(2, "托盤可用性", "找不到 Shell_TrayWnd（托盤可能不可用）");
    } else {
        HWND host = CreateWindowExW(0, L"STATIC", L"QM9DiagTray", 0, 0, 0,
                                    0, 0, nullptr, nullptr, nullptr, nullptr);
        if (!host) {
            report(1, "托盤可用性", "建立托盤承載視窗失敗");
        } else {
            NOTIFYICONDATAW nid = {};
            nid.cbSize = sizeof(nid);
            nid.hWnd = host;
            nid.uID = 0x51D1;
            nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP;
            nid.uCallbackMessage = 0x464;
            nid.hIcon = LoadIconW(nullptr, MAKEINTRESOURCEW(32512));
            wcscpy_s(nid.szTip, L"QM9 診斷測試");
            BOOL added = Shell_NotifyIconW(NIM_ADD, &nid);
            BOOL deleted = Shell_NotifyIconW(NIM_DELETE, &nid);
            report(added ? 0 : 2, "托盤可用性",
                   added ? "托盤圖示加入/移除成功（刪除回 " +
                               std::string(deleted ? "真" : "假") + "）"
                         : "Shell_NotifyIcon ADD 失敗");
            DestroyWindow(host);
        }
    }
}

// Python 子程序：引擎/邏輯冒煙（QM9_診斷.py --child）
static void sec_python() {
    section("Python 引擎與邏輯冒煙（子程序）");
    std::wstring script = join(g_root, L"QM9_診斷.py");
    if (!file_exists(script)) {
        report(1, "Python 診斷腳本", "QM9_診斷.py 不存在，引擎冒煙未測");
        return;
    }
    const wchar_t* pys[] = {L"py.exe -3", L"python.exe", L"python3.exe"};
    std::string out;
    int code = -1;
    std::wstring used;
    // 清單41：cp950 系統下 Python 子程序 stdout 預設 cp950，報告含
    // U+2015 等字元會 UnicodeEncodeError 崩潰。強制子程序 UTF-8
    // 輸出（診斷 py 本身亦 reconfigure，雙重保險），測完還原環境。
    wchar_t old_io[64] = {}, old_utf8[64] = {};
    DWORD n_io = GetEnvironmentVariableW(L"PYTHONIOENCODING", old_io, 64);
    DWORD n_utf8 = GetEnvironmentVariableW(L"PYTHONUTF8", old_utf8, 64);
    SetEnvironmentVariableW(L"PYTHONIOENCODING", L"utf-8");
    SetEnvironmentVariableW(L"PYTHONUTF8", L"1");
    for (auto py : pys) {
        std::wstring cmd = std::wstring(py) + L" \"" + script +
                           L"\" --child";
        code = run_capture(cmd, 600000, out);
        if (code != -1) { used = py; break; }
    }
    SetEnvironmentVariableW(L"PYTHONIOENCODING",
                            n_io ? old_io : nullptr);
    SetEnvironmentVariableW(L"PYTHONUTF8", n_utf8 ? old_utf8 : nullptr);
    if (code == -1) {
        report(1, "Python 引擎冒煙",
               "找不到 Python（py/python/python3 皆不可用），引擎冒煙"
               "未測；請安裝 Python 3 後重跑，或用 build.bat 打包的"
               " QM9.exe 執行主程式");
        return;
    }
    if (code == -2) {
        report(2, "Python 引擎冒煙", "逾時 600 秒已終止，部分輸出如下");
    }
    // 併入子報告（去掉其標題四行與結尾彙總，彙總數字併入總計）
    int p = 0, f = 0, w = 0, s = 0;
    bool have_summary = false;
    size_t pos = 0;
    int line_no = 0;
    while (pos < out.size()) {
        size_t eol = out.find('\n', pos);
        std::string line = out.substr(
            pos, eol == std::string::npos ? std::string::npos : eol - pos);
        pos = eol == std::string::npos ? out.size() : eol + 1;
        if (!line.empty() && line.back() == '\r') line.pop_back();
        line_no++;
        if (line_no <= 4) continue;
        if (line.rfind("彙總：", 0) == 0) {
            have_summary = sscanf(
                line.c_str(), "彙總：PASS %d、FAIL %d、警告 %d、跳過 %d",
                &p, &f, &w, &s) == 4;
            continue;
        }
        if (line.rfind("失敗清單", 0) == 0 ||
            line.rfind("  - ", 0) == 0 ||
            line.rfind("請把本報告", 0) == 0) {
            if (line.rfind("  - ", 0) == 0) g_failures.push_back(line.substr(4));
            continue;
        }
        if (!line.empty()) emit(line);
    }
    if (!have_summary) {
        // 清單41：子程序崩潰/逾時未產生彙總行，明確記 FAIL，
        // 不再誤報 PASS 0、FAIL 0。上方已併入其錯誤輸出供分析。
        report(1, "Python 引擎冒煙彙總",
               "子程序崩潰或未完成（以 " + narrow(used) +
                   " 執行，結束碼 " + std::to_string(code) +
                   "，未產生彙總），引擎冒煙未完成，"
                   "請把上方錯誤一併貼回");
        return;
    }
    g_pass += p; g_fail += f; g_warn += w; g_skip += s;
    report(f ? 1 : 0, "Python 引擎冒煙彙總",
           "以 " + narrow(used) + " 執行：PASS " + std::to_string(p) +
               "、FAIL " + std::to_string(f) + "、警告 " +
               std::to_string(w) + "、跳過 " + std::to_string(s));
    // 上行本身不重複計入（已併入子計數）：回退本行計數
    if (f) { g_fail--; g_failures.pop_back(); } else g_pass--;
    if (code != 0 && code != 1 && code != -2) {
        // 彙總存在但結束碼異常（0=全過、1=有 FAIL 屬正常）
        report(1, "Python 子程序結束碼",
               "異常結束碼 " + std::to_string(code) +
                   "，彙總可能不完整");
    }
}

// 清單46：診斷產物清單（Python 段產生的檔案，供整包上傳驗證；
// SHA-256 見上方 Python 段產物清單）
static void sec_artifacts() {
    section("診斷產物（原生 exe 複核）");
    std::wstring dir = join(g_root, L"QM9_診斷產物");
    WIN32_FIND_DATAW fd;
    HANDLE h = FindFirstFileW(join(dir, L"*").c_str(), &fd);
    if (h == INVALID_HANDLE_VALUE) {
        report(2, "診斷產物", "QM9_診斷產物/ 不存在或為空"
               "（Python 段未產生產物）");
        return;
    }
    int count = 0;
    do {
        if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) continue;
        count++;
        long long sz = ((long long)fd.nFileSizeHigh << 32) |
                       fd.nFileSizeLow;
        emit("    " + narrow(fd.cFileName) + " " +
             std::to_string(sz) + " B");
    } while (FindNextFileW(h, &fd));
    FindClose(h);
    if (count)
        report(0, "診斷產物複核",
               "共 " + std::to_string(count) +
               " 檔在 QM9_診斷產物/，可整包上傳給維護者驗證"
               "（SHA-256 見 Python 段）");
    else
        report(2, "診斷產物", "QM9_診斷產物/ 為空");
}


// ---------------------------------------------------------------- GUI
// 清單51：原生 GUI 介面（繁體中文）：開始測試按鈕、進度條、逐項
// 結果清單（PASS 綠/FAIL 紅/警告 橙/跳過 灰）、彙總、開啟報告/
// 產物資料夾、複製報告。測試在工作執行緒跑，emit() 以 PostMessage
// 把每行送到 GUI；報告檔與主控台（--console）輸出相容保留。
#include <commctrl.h>
static HWND g_hwnd = nullptr, g_list = nullptr, g_prog = nullptr;
static HWND g_summary = nullptr, g_btn_start = nullptr;
static bool g_gui = false, g_running = false;
#define WM_DIAG_LINE (WM_APP + 1)
#define WM_DIAG_DONE (WM_APP + 2)
#define IDC_START 101
#define IDC_REPORT 102
#define IDC_ART 103
#define IDC_COPY 104

static int run_all_tests();  // 前向宣告（下方定義）

static void gui_post_line(const std::string& line) {
    if (!g_gui || !g_hwnd) return;
    auto* p = new std::wstring(widen(line));
    if (!PostMessageW(g_hwnd, WM_DIAG_LINE, 0, (LPARAM)p)) delete p;
}

static DWORD WINAPI diag_thread(LPVOID) {
    int rc = run_all_tests();
    PostMessageW(g_hwnd, WM_DIAG_DONE, (WPARAM)rc, 0);
    return 0;
}

static void copy_report_clipboard() {
    if (!OpenClipboard(g_hwnd)) return;
    EmptyClipboard();
    std::wstring w = widen(g_report);
    HGLOBAL h = GlobalAlloc(GMEM_MOVEABLE, (w.size() + 1) * sizeof(wchar_t));
    if (h) {
        void* p = GlobalLock(h);
        memcpy(p, w.c_str(), (w.size() + 1) * sizeof(wchar_t));
        GlobalUnlock(h);
        if (!SetClipboardData(CF_UNICODETEXT, h)) GlobalFree(h);
    }
    CloseClipboard();
}

static LRESULT CALLBACK diag_wndproc(HWND hwnd, UINT msg, WPARAM wp,
                                     LPARAM lp) {
    switch (msg) {
    case WM_CREATE: {
        HFONT font = CreateFontW(-16, 0, 0, 0, FW_NORMAL, 0, 0, 0,
                                 CHINESEBIG5_CHARSET, 0, 0, 0, 0,
                                 L"微軟正黑體");
        auto mk = [&](const wchar_t* cls, const wchar_t* text, DWORD style,
                      int x, int y, int w, int h, int id) {
            HWND c = CreateWindowExW(0, cls, text, WS_CHILD | WS_VISIBLE |
                                     style, x, y, w, h, hwnd,
                                     (HMENU)(INT_PTR)id, nullptr, nullptr);
            SendMessageW(c, WM_SETFONT, (WPARAM)font, TRUE);
            return c;
        };
        mk(L"STATIC", L"QM9 全工具診斷（清單51）", 0, 16, 12, 420, 24, 0);
        g_btn_start = mk(L"BUTTON", L"開始測試", BS_PUSHBUTTON,
                         16, 44, 120, 32, IDC_START);
        mk(L"BUTTON", L"開啟報告", BS_PUSHBUTTON, 148, 44, 120, 32,
           IDC_REPORT);
        mk(L"BUTTON", L"開啟產物資料夾", BS_PUSHBUTTON, 280, 44, 150, 32,
           IDC_ART);
        mk(L"BUTTON", L"複製報告", BS_PUSHBUTTON, 442, 44, 120, 32,
           IDC_COPY);
        g_prog = mk(PROGRESS_CLASSW, L"", PBS_MARQUEE, 16, 86, 700, 18, 0);
        g_summary = mk(L"STATIC", L"尚未測試，按「開始測試」一鍵測全工具。",
                       0, 16, 112, 700, 24, 0);
        g_list = mk(L"LISTBOX", L"",
                    LBS_OWNERDRAWFIXED | LBS_HASSTRINGS | WS_VSCROLL |
                    WS_BORDER, 16, 142, 700, 430, 0);
        return 0;
    }
    case WM_DIAG_LINE: {
        auto* p = (std::wstring*)lp;
        int idx = (int)SendMessageW(g_list, LB_ADDSTRING, 0,
                                    (LPARAM)p->c_str());
        int status = 4;
        if (p->rfind(L"[PASS]", 0) == 0) status = 0;
        else if (p->rfind(L"[FAIL]", 0) == 0) status = 1;
        else if (p->rfind(L"[警告]", 0) == 0) status = 2;
        else if (p->rfind(L"[跳過]", 0) == 0) status = 3;
        if (idx >= 0) {
            SendMessageW(g_list, LB_SETITEMDATA, idx, status);
            SendMessageW(g_list, LB_SETTOPINDEX, idx, 0);
        }
        delete p;
        return 0;
    }
    case WM_MEASUREITEM: {
        auto* mi = (MEASUREITEMSTRUCT*)lp;
        mi->itemHeight = 20;
        return TRUE;
    }
    case WM_DRAWITEM: {
        auto* di = (DRAWITEMSTRUCT*)lp;
        if (di->itemID == (UINT)-1) return TRUE;
        wchar_t buf[1024] = {};
        SendMessageW(g_list, LB_GETTEXT, di->itemID, (LPARAM)buf);
        int status = (int)di->itemData;
        COLORREF color = status == 0 ? RGB(0, 128, 0)
                         : status == 1 ? RGB(200, 0, 0)
                         : status == 2 ? RGB(200, 120, 0)
                         : status == 3 ? RGB(128, 128, 128)
                                       : RGB(0, 0, 0);
        FillRect(di->hDC, &di->rcItem,
                 (HBRUSH)GetStockObject(WHITE_BRUSH));
        SetTextColor(di->hDC, color);
        SetBkMode(di->hDC, TRANSPARENT);
        DrawTextW(di->hDC, buf, -1, &di->rcItem,
                  DT_LEFT | DT_VCENTER | DT_SINGLELINE |
                  DT_END_ELLIPSIS);
        return TRUE;
    }
    case WM_DIAG_DONE: {
        g_running = false;
        EnableWindow(g_btn_start, TRUE);
        SendMessageW(g_prog, PBM_SETMARQUEE, FALSE, 0);
        SendMessageW(g_prog, PBM_SETPOS, 100, 0);
        wchar_t buf[256];
        swprintf(buf, 256,
                 L"彙總：PASS %d、FAIL %d、警告 %d、跳過 %d（共 %d 項）",
                 g_pass, g_fail, g_warn, g_skip,
                 g_pass + g_fail + g_warn + g_skip);
        SetWindowTextW(g_summary, buf);
        return 0;
    }
    case WM_COMMAND: {
        int id = LOWORD(wp);
        if (id == IDC_START && !g_running) {
            g_running = true;
            g_report.clear();
            g_pass = g_fail = g_warn = g_skip = 0;
            g_failures.clear();
            SendMessageW(g_list, LB_RESETCONTENT, 0, 0);
            EnableWindow(g_btn_start, FALSE);
            SendMessageW(g_prog, PBM_SETMARQUEE, TRUE, 30);
            SetWindowTextW(g_summary, L"測試中，請稍候…");
            HANDLE t = CreateThread(nullptr, 0, diag_thread, nullptr,
                                    0, nullptr);
            if (t) CloseHandle(t);
        } else if (id == IDC_REPORT) {
            ShellExecuteW(hwnd, L"open",
                          join(g_root, L"QM9_診斷報告.txt").c_str(),
                          nullptr, nullptr, SW_SHOWNORMAL);
        } else if (id == IDC_ART) {
            ShellExecuteW(hwnd, L"open",
                          join(g_root, L"QM9_診斷產物").c_str(),
                          nullptr, nullptr, SW_SHOWNORMAL);
        } else if (id == IDC_COPY) {
            copy_report_clipboard();
            SetWindowTextW(g_summary, L"報告已複製到剪貼簿，可貼回分析。");
        }
        return 0;
    }
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

static int run_gui() {
    g_gui = true;
    INITCOMMONCONTROLSEX icc = {sizeof(icc), ICC_PROGRESS_CLASS};
    InitCommonControlsEx(&icc);
    WNDCLASSW wc = {};
    wc.lpfnWndProc = diag_wndproc;
    wc.hInstance = GetModuleHandleW(nullptr);
    wc.hCursor = LoadCursorW(nullptr, IDC_ARROW);
    wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    wc.lpszClassName = L"QM9DiagGUI49";
    RegisterClassW(&wc);
    g_hwnd = CreateWindowExW(0, L"QM9DiagGUI49",
                             L"QM9 全工具診斷工具",
                             WS_OVERLAPPEDWINDOW, CW_USEDEFAULT,
                             CW_USEDEFAULT, 748, 640, nullptr, nullptr,
                             wc.hInstance, nullptr);
    if (!g_hwnd) return 1;
    ShowWindow(g_hwnd, SW_SHOWNORMAL);
    UpdateWindow(g_hwnd);
    MSG msg;
    while (GetMessageW(&msg, nullptr, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return g_fail ? 1 : 0;
}


static int run_all_tests() {
    wchar_t exe[MAX_PATH] = {};
    GetModuleFileNameW(nullptr, exe, MAX_PATH);
    std::wstring exe_dir = exe;
    size_t slash = exe_dir.find_last_of(L'\\');
    if (slash != std::wstring::npos) exe_dir = exe_dir.substr(0, slash);
    // 專案根：exe 旁有 QM9_診斷.py 用 exe 目錄，否則上一層
    if (file_exists(join(exe_dir, L"QM9_診斷.py"))) {
        g_root = exe_dir;
    } else {
        std::wstring parent = exe_dir;
        size_t s2 = parent.find_last_of(L'\\');
        if (s2 != std::wstring::npos) parent = parent.substr(0, s2);
        g_root = file_exists(join(parent, L"QM9_診斷.py")) ? parent
                                                            : exe_dir;
    }
    SYSTEMTIME st;
    GetLocalTime(&st);
    char when[64];
    snprintf(when, sizeof(when), "%04d-%02d-%02d %02d:%02d:%02d", st.wYear,
             st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond);
    emit("QM9 全工具診斷報告（按鍵精靈9 Python 復刻版 Step16 清單51）");
    emit(std::string("產生時間：") + when);
    emit("專案目錄：" + narrow(g_root));
    emit("安全原則：不真按鍵、不改系統設定、不連網、不執行原版檔案。");
    sec_env();
    sec_files();
    sec_native_run();
    sec_elf();
    sec_windows();
    sec_python();
    sec_artifacts();
    emit("");
    char buf[160];
    snprintf(buf, sizeof(buf),
             "彙總：PASS %d、FAIL %d、警告 %d、跳過 %d（共 %d 項）",
             g_pass, g_fail, g_warn, g_skip,
             g_pass + g_fail + g_warn + g_skip);
    emit(buf);
    if (g_failures.empty()) {
        emit("失敗清單：無");
    } else {
        emit("失敗清單：");
        for (auto& f : g_failures) emit("  - " + f);
    }
    emit("請把本報告全部內容複製貼回給維護者分析。");
    std::wstring out_path = join(g_root, L"QM9_診斷報告.txt");
    FILE* f = _wfopen(out_path.c_str(), L"wb");
    if (f) {
        fwrite("\xEF\xBB\xBF", 1, 3, f);   // UTF-8 BOM，記事本不亂碼
        fwrite(g_report.c_str(), 1, g_report.size(), f);
        fclose(f);
        emit("");
        emit("報告已寫入：" + narrow(out_path));
    } else {
        emit("");
        emit("警告：報告檔寫入失敗，請複製上方主控台內容。");
    }
    return g_fail ? 1 : 0;
}

static bool has_arg(const wchar_t* want) {
    int argc = 0;
    wchar_t** argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    bool found = false;
    for (int i = 1; i < argc; i++)
        if (!wcscmp(argv[i], want)) found = true;
    if (argv) LocalFree(argv);
    return found;
}

// 雙擊（無參數）開 GUI；--console/--no-pause 保留主控台一鍵測試相容。
int wmain(int argc, wchar_t** argv) {
    bool console = false, no_pause = false;
    for (int i = 1; i < argc; i++) {
        if (!wcscmp(argv[i], L"--console")) console = true;
        if (!wcscmp(argv[i], L"--no-pause")) { console = true; no_pause = true; }
    }
    if (!console) return run_gui();
    SetConsoleOutputCP(CP_UTF8);
    SetConsoleCP(CP_UTF8);
    int rc = run_all_tests();
    if (!no_pause) {
        emit("按 Enter 關閉視窗。");
        getchar();
    }
    return rc;
}

int WINAPI wWinMain(HINSTANCE, HINSTANCE, LPWSTR, int) {
    if (has_arg(L"--console") || has_arg(L"--no-pause")) {
        AllocConsole();
        FILE* f = nullptr;
        freopen_s(&f, "CONOUT$", "w", stdout);
        SetConsoleOutputCP(CP_UTF8);
        SetConsoleCP(CP_UTF8);
        int rc = run_all_tests();
        if (!has_arg(L"--no-pause")) {
            emit("按 Enter 關閉視窗。");
            getchar();
        }
        return rc;
    }
    return run_gui();
}
