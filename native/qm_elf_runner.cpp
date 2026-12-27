// qm_elf_runner.cpp - native elf (xiao-jing-ling) runner, Step16 list47.
// List46: user screenshot showed tab/button text clipped (script-name
// tab 50DU too narrow for 7 CJK chars, save/restore 40DU, labels 8DU
// high) at 125% DPI. Fix: per-monitor DPI awareness + DU scale by
// system DPI, tab width measured from actual text, wider save/restore
// buttons, taller labels/checkboxes, list columns leave border room.
// List38: UNICODE build (ListView macros were ANSI -> garbled
// columns on real device), wide ini/path APIs, shield helper
// lookup in both exe dir and native subdir, footer not clipped.
//
// UI follows the original free-type template (mmt/.mt9) resources,
// statically parsed (list27 evidence): main DIALOG 102 (421x271 DU,
// title, TAB area at y=48, footer), script page DIALOG 129 (list +
// buttons at y=172), settings page DIALOG 135, description page
// DIALOG 150, about page DIALOG 130, auto-run DIALOG 145 text,
// hotkey page DIALOG 186 labels. Icon = template GRPICON 128 group
// (elf.ico, embedded via qm_elf_runner.rc). Dialog units converted
// x*1.5 / y*1.625 (96 DPI baseline, same as list24).
// The Q-language engine itself remains Python (qm_runner.py) -
// disclosed, not faked. This shell launches/stops/pauses it.
// Usage: qm_elf_runner.exe [elf_dir]   (default: exe directory)
#define WIN32_LEAN_AND_MEAN
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <commctrl.h>
#include <shellapi.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

static std::string g_dir;
static std::wstring g_dir_w;
static PROCESS_INFORMATION g_child = {};
static bool g_child_running = false;
static bool g_paused = false;
static HWND g_main = nullptr, g_list = nullptr, g_status = nullptr;
static HWND g_pages[4] = {};
static int g_page = 0;
static int g_end_vk = 123, g_end_mod = 0;
static bool g_capture_hotkey = false;
static int g_auto_secs = 0;
static std::wstring g_title;
static bool g_shield = false;
#define WM_TRAYICON (WM_USER + 0x64)  // original callback 0x464

// List46: scale DU by system DPI (96 baseline); without this a
// 125%/150% display bitmap-stretches the window and CJK text in
// fixed-width buttons clips.
static double g_scale = 1.0;
static int DX(int du) { return (int)(du * 1.5 * g_scale + 0.5); }
static int DY(int du) { return (int)(du * 1.625 * g_scale + 0.5); }

static std::wstring widen(const std::string& s) {
    if (s.empty()) return L"";
    int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, s.c_str(), -1, nullptr, 0);
    if (n <= 0) {  // fall back to ANSI codepage (ini may be CP950)
        n = MultiByteToWideChar(CP_ACP, 0, s.c_str(), -1, nullptr, 0);
        if (n <= 0) return L"";
        std::wstring w(n - 1, 0);
        MultiByteToWideChar(CP_ACP, 0, s.c_str(), -1, &w[0], n);
        return w;
    }
    std::wstring w(n - 1, 0);
    MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, s.c_str(), -1, &w[0], n);
    return w;
}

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
// List38: ini file name is Chinese; ANSI APIs with UTF-8 bytes
// missed the file on CP950 systems. Use wide APIs throughout.
static std::wstring ini_path_w() { return g_dir_w + L"\\\u5c0f\u7cbe\u9748.ini"; }
// List45: GetPrivateProfileStringW treats a BOM-less ini as ANSI
// (CP950), so UTF-8 values written by Python (script name tab)
// became mojibake on real device. Parse the file manually:
// UTF-16LE/BOM, UTF-8 (strict), else CP950 fallback via widen().
static std::wstring read_ini_text() {
    HANDLE f = CreateFileW(ini_path_w().c_str(), GENERIC_READ,
                           FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                           FILE_ATTRIBUTE_NORMAL, nullptr);
    if (f == INVALID_HANDLE_VALUE) return L"";
    DWORD sz = GetFileSize(f, nullptr);
    std::string bytes(sz, 0);
    DWORD got = 0;
    ReadFile(f, &bytes[0], sz, &got, nullptr);
    CloseHandle(f);
    bytes.resize(got);
    if (got >= 2 && (unsigned char)bytes[0] == 0xFF &&
        (unsigned char)bytes[1] == 0xFE)
        return std::wstring((wchar_t*)(bytes.data() + 2),
                            (got - 2) / 2);
    if (got >= 3 && (unsigned char)bytes[0] == 0xEF &&
        (unsigned char)bytes[1] == 0xBB &&
        (unsigned char)bytes[2] == 0xBF)
        bytes.erase(0, 3);
    return widen(bytes);
}
static std::wstring trim_w(std::wstring v) {
    size_t a = v.find_first_not_of(L" \t\r\n");
    if (a == std::wstring::npos) return L"";
    size_t b = v.find_last_not_of(L" \t\r\n");
    return v.substr(a, b - a + 1);
}
static std::string ini_get(const char* sec, const char* key,
                           const char* fb = "") {
    std::wstring text = read_ini_text(), cur;
    std::wstring wsec = widen(sec), wkey = widen(key);
    size_t pos = 0;
    while (pos < text.size()) {
        size_t eol = text.find(L'\n', pos);
        if (eol == std::wstring::npos) eol = text.size();
        std::wstring line = trim_w(text.substr(pos, eol - pos));
        pos = eol + 1;
        if (line.size() >= 2 && line[0] == L'[' &&
            line[line.size() - 1] == L']') {
            cur = trim_w(line.substr(1, line.size() - 2));
            continue;
        }
        size_t eq = line.find(L'=');
        if (eq == std::wstring::npos || cur != wsec) continue;
        if (trim_w(line.substr(0, eq)) == wkey)
            return narrow(trim_w(line.substr(eq + 1)));
    }
    return fb;
}
static int ini_int(const char* sec, const char* key, int fb) {
    std::string v = ini_get(sec, key, "");
    return v.empty() ? fb : std::atoi(v.c_str());
}
static void ini_set(const char* sec, const char* key, const char* val) {
    // Rewrite whole file as UTF-8, preserving other lines/values.
    std::wstring text = read_ini_text(), cur, out;
    std::wstring wsec = widen(sec), wkey = widen(key);
    bool done = false, in_sec = false;
    size_t pos = 0;
    while (pos < text.size()) {
        size_t eol = text.find(L'\n', pos);
        if (eol == std::wstring::npos) eol = text.size();
        std::wstring raw = text.substr(pos, eol - pos);
        std::wstring line = trim_w(raw);
        pos = eol + 1;
        if (line.size() >= 2 && line[0] == L'[' &&
            line[line.size() - 1] == L']') {
            if (in_sec && !done) {
                out += wkey + L"=" + widen(val) + L"\r\n";
                done = true;
            }
            cur = trim_w(line.substr(1, line.size() - 2));
            in_sec = (cur == wsec);
        } else if (in_sec && !done) {
            size_t eq = line.find(L'=');
            if (eq != std::wstring::npos &&
                trim_w(line.substr(0, eq)) == wkey) {
                raw = wkey + L"=" + widen(val);
                done = true;
            }
        }
        out += raw + L"\r\n";
    }
    if (!done) {
        if (!in_sec) out += L"[" + wsec + L"]\r\n";
        out += wkey + L"=" + widen(val) + L"\r\n";
    }
    std::string bytes = narrow(out);
    HANDLE f = CreateFileW(ini_path_w().c_str(), GENERIC_WRITE, 0,
                           nullptr, CREATE_ALWAYS,
                           FILE_ATTRIBUTE_NORMAL, nullptr);
    if (f == INVALID_HANDLE_VALUE) return;
    DWORD put = 0;
    WriteFile(f, bytes.data(), (DWORD)bytes.size(), &put, nullptr);
    CloseHandle(f);
}

static void set_status(const std::wstring& s) {
    if (g_status) SetWindowTextW(g_status, s.c_str());
}

static bool launch_engine() {
    if (g_child_running) return true;
    std::wstring runner = g_dir_w + L"\\qm_runner.py";
    if (GetFileAttributesW(runner.c_str()) == INVALID_FILE_ATTRIBUTES) {
        // Also accept parent dir (runner opened from native subdir).
        std::wstring up = g_dir_w + L"\\..\\qm_runner.py";
        if (GetFileAttributesW(up.c_str()) != INVALID_FILE_ATTRIBUTES)
            runner = up;
        else {
            MessageBoxW(g_main, L"\u627e\u4e0d\u5230 qm_runner.py\uff0c\u8acb\u5c07\u5c0f\u7cbe\u9748\u653e\u5728\u7a0b\u5f0f\u76ee\u9304\u4e2d\u958b\u555f\u3002",
                        g_title.c_str(), MB_ICONERROR);
            return false;
        }
    }
    const wchar_t* pys[] = {L"pythonw.exe", L"python.exe", L"py.exe", nullptr};
    for (int i = 0; pys[i]; i++) {
        std::wstring cmd = std::wstring(L"\"") + pys[i] + L"\" \"" + runner + L"\"";
        STARTUPINFOW si = {};
        si.cb = sizeof(si);
        if (CreateProcessW(nullptr, &cmd[0], nullptr, nullptr, FALSE, 0,
                           nullptr, g_dir_w.c_str(), &si, &g_child)) {
            g_child_running = true;
            g_paused = false;
            set_status(L"\u6b63\u5728\u904b\u884c\u2026");
            return true;
        }
    }
    MessageBoxW(g_main, L"\u627e\u4e0d\u5230 Python\uff0c\u8acb\u5b89\u88dd Python \u5f8c\u518d\u555f\u52d5\u3002",
                g_title.c_str(), MB_ICONERROR);
    return false;
}

static void stop_engine() {
    if (!g_child_running) return;
    TerminateProcess(g_child.hProcess, 0);
    WaitForSingleObject(g_child.hProcess, 3000);
    CloseHandle(g_child.hThread);
    CloseHandle(g_child.hProcess);
    g_child_running = false;
    g_paused = false;
}

typedef LONG(WINAPI* NtProcFn)(HANDLE);
static bool pause_engine(bool pause) {
    if (!g_child_running) return false;
    HMODULE ntdll = GetModuleHandleA("ntdll.dll");
    NtProcFn fn = (NtProcFn)GetProcAddress(
        ntdll, pause ? "NtSuspendProcess" : "NtResumeProcess");
    if (!fn) return false;
    if (fn(g_child.hProcess) == 0) { g_paused = pause; return true; }
    return false;
}

static HFONT g_font = nullptr;
static HWND mk(HWND parent, const wchar_t* cls, const wchar_t* text,
               DWORD style, int x, int y, int w, int h, int id) {
    HWND c = CreateWindowExW(0, cls, text, WS_CHILD | WS_VISIBLE | style,
                             DX(x), DY(y), DX(w), DY(h), parent,
                             (HMENU)(INT_PTR)id, GetModuleHandleA(nullptr),
                             nullptr);
    SendMessageW(c, WM_SETFONT, (WPARAM)g_font, TRUE);
    return c;
}
// Page-local coords: pages sit in TAB area (0,48,421,199); page content
// dialogs are 416x194 starting at (2,50) approx. Controls below use
// original page-dialog DU coords offset by page origin.
static HWND mkp(int page, const wchar_t* cls, const wchar_t* text,
                DWORD style, int x, int y, int w, int h, int id) {
    return mk(g_pages[page], cls, text, style, x, y, w, h, id);
}

// List46: width (in DU) needed to show text fully with the UI font,
// plus button padding. Used for tab buttons whose label is the
// script name (arbitrary length) - fixed 50DU clipped 7 CJK chars.
static int text_width_du(const wchar_t* text) {
    HDC dc = GetDC(nullptr);
    if (!dc) return 50;
    HFONT old = (HFONT)SelectObject(dc, g_font);
    SIZE sz = {};
    GetTextExtentPoint32W(dc, text, (int)std::wcslen(text), &sz);
    SelectObject(dc, old);
    ReleaseDC(nullptr, dc);
    // List47: real-device diag at 125% DPI measured script-name tab
    // text 133px vs control 128px (padding too tight / font metric
    // variance). Add generous padding so text never clips.
    int du = (int)(sz.cx / (1.5 * g_scale) + 0.5) + 24;  // padding
    return du < 56 ? 56 : (du > 220 ? 220 : du);
}

enum {
    IDC_TAB0 = 2000, IDC_LIST = 1005, IDC_RUN = 1055, IDC_PAUSE = 1056,
    IDC_STOP = 1057, IDC_HOTKEY = 1003, IDC_SAVE = 1001, IDC_RESTORE = 1002,
    IDC_MODE0 = 1048, IDC_PRIO = 1052, IDC_SOUND = 1040, IDC_BOOT = 1026,
    IDC_SET_SAVE = 1, IDC_SET_DEF = 2, IDC_NOAUTO = 3000
};

static void show_page(int p) {
    g_page = p;
    for (int i = 0; i < 4; i++)
        ShowWindow(g_pages[i], i == p ? SW_SHOW : SW_HIDE);
}

static void build_pages(HWND hwnd) {
    // TAB area DIALOG 102 id1024 (0,48,421,199); tab strip on top.
    // List28 proven order (AddPage @0x417630): description(61993)
    // -> script page(129, title=script name) -> settings(61991)
    // -> statement(61992). HideScriptPage/HideSettingPage delete.
    std::string sname = ini_get("Elf", "script0_name", "");
    if (sname.empty()) sname = ini_get("BuildInfo", "PrimaryMacro", "\xe8\x85\xb3\xe6\x9c\xac");
    static std::wstring script_tab;
    script_tab = widen(sname);
    const wchar_t* tabs[4] = {L"軟體說明", script_tab.c_str(),
                              L"設置", L"聲明"};
    int hide_script = ini_int("BuildInfo", "HideScriptPage", 0);
    int hide_setting = ini_int("BuildInfo", "HideSettingPage", 0);
    int tx = 2;
    for (int i = 0; i < 4; i++) {
        if ((i == 1 && hide_script) || (i == 2 && hide_setting)) continue;
        int tw = text_width_du(tabs[i]);  // List46: fit full text
        mk(hwnd, L"BUTTON", tabs[i], BS_PUSHBUTTON, tx, 48, tw, 15,
           IDC_TAB0 + i);
        tx += tw + 2;
    }
    for (int i = 0; i < 4; i++) {
        g_pages[i] = CreateWindowExW(
            0, L"STATIC", L"", WS_CHILD | SS_LEFT, DX(2), DY(63), DX(416),
            DY(194), hwnd, nullptr, GetModuleHandleA(nullptr), nullptr);
    }
    // --- Script page (DIALOG 129) ---
    g_list = mkp(1, L"SysListView32", L"", WS_BORDER | WS_TABSTOP | LVS_REPORT | LVS_NOSORTHEADER | LVS_EDITLABELS,
                 7, 7, 402, 162, IDC_LIST);
    // List28: columns are user-var list STRING 61942/61943,
    // LVCFMT_CENTER, width ratio ~2:1, exstyle FULLROWSELECT|
    // GRIDLINES (0x21); empty shows STRING 62002.
    ListView_SetExtendedListViewStyle(g_list, 0x21);
    SendMessageW(ListView_GetHeader(g_list), WM_SETFONT,
                 (WPARAM)g_font, TRUE);
    LVCOLUMNW col = {};
    col.mask = LVCF_TEXT | LVCF_WIDTH | LVCF_FMT;
    col.fmt = LVCFMT_CENTER;
    col.cx = DX(260);  // List46: leave border/scrollbar room
    col.pszText = (LPWSTR)L"可以自定義的內容";  // List47: was commented out
    SendMessageW(g_list, LVM_INSERTCOLUMNW, 0, (LPARAM)&col);
    col.cx = DX(132); col.pszText = (LPWSTR)L"設置(按一下修改)";
    SendMessageW(g_list, LVM_INSERTCOLUMNW, 1, (LPARAM)&col);
    {
        LVITEMW it = {};
        it.mask = LVIF_TEXT;
        it.pszText = (LPWSTR)L"沒有自定義的內容";
        SendMessageW(g_list, LVM_INSERTITEMW, 0, (LPARAM)&it);
    }
    mkp(1, L"BUTTON", L"啟動", BS_PUSHBUTTON, 7, 172, 65, 19, IDC_RUN);
    mkp(1, L"BUTTON", L"暫停/繼續", BS_PUSHBUTTON, 76, 172, 65, 19, IDC_PAUSE);
    mkp(1, L"BUTTON", L"中止", BS_PUSHBUTTON, 145, 172, 65, 19, IDC_STOP);
    mkp(1, L"BUTTON", L"修改熱鍵", BS_PUSHBUTTON, 214, 172, 65, 19, IDC_HOTKEY);
    mkp(1, L"BUTTON", L"保存設置", BS_DEFPUSHBUTTON, 302, 172, 52, 19, IDC_SAVE);  // List46: 40DU clipped
    mkp(1, L"BUTTON", L"還原設置", BS_PUSHBUTTON, 357, 172, 52, 19, IDC_RESTORE);
    // --- Settings page (DIALOG 135) ---
    mkp(2, L"BUTTON", L"熱鍵模式", BS_GROUPBOX, 7, 27, 83, 121, -1);
    const wchar_t* modes[4] = {L"普通模式",
                               L"增強模式",
                               L"硬鍵模式",
                               L"軟體模式"};
    int mode = ini_int("Elf", "hotkey_mode", 0);
    for (int i = 0; i < 4; i++) {
        HWND r = mkp(2, L"BUTTON", modes[i],
                     BS_AUTORADIOBUTTON | (i == 0 ? WS_GROUP : 0),
                     20, 47 + i * 25, 56, 15, IDC_MODE0 + i);  // List46 taller/wider
        if (i == mode) SendMessageW(r, BM_SETCHECK, BST_CHECKED, 0);
    }
    mkp(2, L"BUTTON", L"進程優先順序", BS_GROUPBOX, 105, 27, 171, 61, -1);
    const wchar_t* prio[6] = {L"最低", L"低", L"中",
                              L"較高", L"高", L"最高"};
    const int prio_x[6] = {128, 152, 175, 193, 217, 235};
    for (int i = 0; i < 6; i++)
        mkp(2, L"STATIC", prio[i], SS_LEFT, prio_x[i], 44, 22, 12, -1);  // List46: 8DU clipped
    HWND slider = mkp(2, L"msctls_trackbar32", L"", TBS_AUTOTICKS, 126, 54,
                      126, 21, IDC_PRIO);
    SendMessageW(slider, 0x0406 /*TBM_SETRANGE*/, TRUE, MAKELONG(0, 5));
    SendMessageW(slider, 0x0405 /*TBM_SETPOS*/, TRUE,
                 ini_int("Elf", "priority", 2));
    HWND sound = mkp(2, L"BUTTON", L"聲音提示",
                     BS_AUTOCHECKBOX, 105, 107, 171, 14, IDC_SOUND);
    SendMessageW(sound, BM_SETCHECK,
                 ini_int("Elf", "sound_tip", 1) ? BST_CHECKED : BST_UNCHECKED, 0);
    HWND boot = mkp(2, L"BUTTON", L"開機自動運行",
                    BS_AUTOCHECKBOX, 105, 135, 171, 14, IDC_BOOT);
    SendMessageW(boot, BM_SETCHECK,
                 ini_int("Elf", "boot_run", 0) ? BST_CHECKED : BST_UNCHECKED, 0);
    mkp(2, L"BUTTON", L"保存當前設置", BS_PUSHBUTTON, 287, 132, 64, 19, IDC_SET_SAVE);
    mkp(2, L"BUTTON", L"恢復默認設置", BS_PUSHBUTTON, 287, 103, 64, 19, IDC_SET_DEF);
    // --- Description page (DIALOG 150) ---
    std::string desc = ini_get("Elf", "description", "");
    if (desc.empty()) desc = "\xef\xbc\x88\xe7\x84\xa1\xe8\xbb\x9f\xe9\xab\x94\xe8\xaa\xaa\xe6\x98\x8e\xef\xbc\x89";  // （無軟體說明）
    HWND de = mkp(0, L"EDIT", widen(desc).c_str(),
                  WS_BORDER | WS_VSCROLL | ES_MULTILINE | ES_READONLY |
                      ES_AUTOVSCROLL,  // List46: wrap + scroll, no clipping
                  7, 7, 402, 150, 1048);
    (void)de;
    mkp(0, L"STATIC", L"", SS_LEFT, 7, 159, 402, 28, 1060);
    // --- About page (DIALOG 130) ---
    mkp(3, L"EDIT",
        L"按鍵小精靈\r\n"
        L"本軟體由按鍵精靈生成 www.anjian.com",
        WS_BORDER | WS_VSCROLL | ES_MULTILINE | ES_READONLY |
            ES_AUTOVSCROLL, 7, 7, 306, 180,
        1018);
    mkp(3, L"STATIC", L"線上查殺病毒木馬", SS_LEFT, 325, 19, 84, 12, 1036);
    mkp(3, L"STATIC", L"製作自己的小精靈", SS_LEFT, 325, 39, 84, 12, 1037);
    mkp(3, L"STATIC", L"按鍵精靈官方網站", SS_LEFT, 325, 59, 84, 12, 1038);
    mkp(3, L"BUTTON", L"確定", BS_DEFPUSHBUTTON, 320, 153, 89, 34, 1032);
}

static void save_settings(HWND hwnd) {
    char buf[32];
    for (int i = 0; i < 4; i++)
        if (IsDlgButtonChecked(g_pages[2], IDC_MODE0 + i) == BST_CHECKED) {
            std::snprintf(buf, sizeof(buf), "%d", i);
            ini_set("Elf", "hotkey_mode", buf);
        }
    HWND slider = GetDlgItem(g_pages[2], IDC_PRIO);
    std::snprintf(buf, sizeof(buf), "%d",
                  (int)SendMessageW(slider, 0x0400 /*TBM_GETPOS*/, 0, 0));
    ini_set("Elf", "priority", buf);
    ini_set("Elf", "sound_tip",
            IsDlgButtonChecked(g_pages[2], IDC_SOUND) == BST_CHECKED ? "1" : "0");
    int boot = IsDlgButtonChecked(g_pages[2], IDC_BOOT) == BST_CHECKED;
    ini_set("Elf", "boot_run", boot ? "1" : "0");
    // Boot autostart via HKCU Run (own implementation, disclosed).
    HKEY key;
    if (RegOpenKeyExW(HKEY_CURRENT_USER,
                      L"Software\\Microsoft\\Windows\\CurrentVersion\\Run",
                      0, KEY_SET_VALUE, &key) == ERROR_SUCCESS) {
        wchar_t exe[MAX_PATH];
        GetModuleFileNameW(nullptr, exe, MAX_PATH);
        if (boot)
            RegSetValueExW(key, L"QMElfRunner", 0, REG_SZ, (BYTE*)exe,
                           (DWORD)(std::wcslen(exe) + 1) * sizeof(wchar_t));
        else
            RegDeleteValueW(key, L"QMElfRunner");
        RegCloseKey(key);
    }
    set_status(L"保存設置成功！");
    (void)hwnd;
}

static LRESULT CALLBACK wnd_proc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
    case WM_CREATE: {
        g_main = hwnd;
        g_font = CreateFontW(-(int)(12 * g_scale + 0.5), 0, 0, 0, FW_NORMAL, 0, 0, 0,  // List46 DPI-scaled font
                             CHINESEBIG5_CHARSET, 0, 0, 0, 0,
                             L"Microsoft JhengHei UI");
        // Banner area (DIALOG 102 top 48 DU): icon + title; original
        // free type shows background bitmap + ad WebBrowser there.
        HICON icon = LoadIconW(GetModuleHandleA(nullptr),
                               MAKEINTRESOURCEW(128));
        HWND ic = mk(hwnd, L"STATIC", L"", SS_ICON, 7, 7, 22, 22, -1);
        SendMessageW(ic, STM_SETICON, (WPARAM)icon, 0);
        mk(hwnd, L"STATIC", g_title.c_str(), SS_LEFT, 36, 9, 375, 14, -1);  // List46 wider/taller
        g_status = mk(hwnd, L"STATIC", L"", SS_LEFT, 36, 25, 375, 14, -1);
        // Footer DIALOG 102 id1035 (219,254,199,8) right aligned.
        mk(hwnd, L"STATIC",
           L"兄弟工作組出品",
           SS_RIGHT, 219, 259, 199, 13, 1035);
        build_pages(hwnd);
        show_page(1);
        if (g_auto_secs > 0) {
            wchar_t buf[128];
            std::swprintf(buf, 128,
                          L"按鍵小精靈將在%d秒後自動執行下面的腳本：",
                          g_auto_secs);
            set_status(buf);
            mk(hwnd, L"BUTTON", L"不執行",
               BS_PUSHBUTTON, 340, 26, 50, 17, IDC_NOAUTO);
            SetTimer(hwnd, 3, 1000, nullptr);
        }
        SetTimer(hwnd, 2, 500, nullptr);  // poll child exit
        return 0;
    }
    case WM_TIMER:
        if (wp == 3 && g_auto_secs > 0) {
            if (--g_auto_secs <= 0) {
                KillTimer(hwnd, 3);
                launch_engine();
            }
        }
        if (wp == 2 && g_child_running &&
            WaitForSingleObject(g_child.hProcess, 0) == WAIT_OBJECT_0) {
            CloseHandle(g_child.hThread);
            CloseHandle(g_child.hProcess);
            g_child_running = false;
            set_status(L"腳本已經停止執行");
        }
        return 0;
    case WM_TRAYICON:
        // Proven: left click (0x201) restores; no right-click menu.
        if (lp == WM_LBUTTONUP) {
            ShowWindow(hwnd, SW_RESTORE);
            SetForegroundWindow(hwnd);
        }
        return 0;
    case WM_SYSCOMMAND:
        if ((wp & 0xFFF0) == SC_MINIMIZE) {
            // Proven: minimize hides to tray (NIM_ADD uID=1,
            // uFlags=7, icon GRPICON 149, tip=window title).
            NOTIFYICONDATAW nid = {};
            nid.cbSize = sizeof(nid);
            nid.hWnd = hwnd;
            nid.uID = 1;
            nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP;
            nid.uCallbackMessage = WM_TRAYICON;
            nid.hIcon = LoadIconW(GetModuleHandleA(nullptr),
                                  MAKEINTRESOURCEW(149));
            if (!nid.hIcon)
                nid.hIcon = LoadIconW(GetModuleHandleA(nullptr),
                                      MAKEINTRESOURCEW(128));
            wcsncpy(nid.szTip, g_title.c_str(), 127);
            Shell_NotifyIconW(NIM_ADD, &nid);
            ShowWindow(hwnd, SW_MINIMIZE);
            ShowWindow(hwnd, SW_HIDE);
            return 0;
        }
        break;
    case WM_HOTKEY:
        if (wp == 1) stop_engine();
        return 0;
    case WM_KEYDOWN:
        if (g_capture_hotkey) {
            g_capture_hotkey = false;
            g_end_vk = (int)wp;
            char buf[32];
            std::snprintf(buf, sizeof(buf), "%d", g_end_vk);
            ini_set("Elf", "stop_hotkey", buf);
            UnregisterHotKey(hwnd, 1);
            RegisterHotKey(hwnd, 1, MOD_NOREPEAT, (UINT)g_end_vk);
            set_status(L"中止熱鍵已修改");
            return 0;
        }
        break;
    case WM_COMMAND: {
        int id = LOWORD(wp);
        if (id >= IDC_TAB0 && id < IDC_TAB0 + 4) { show_page(id - IDC_TAB0); return 0; }
        switch (id) {
        case IDC_RUN: launch_engine(); break;
        case IDC_PAUSE:
            if (pause_engine(!g_paused))
                set_status(g_paused ? L"已暫停"
                                    : L"正在運行…");
            break;
        case IDC_STOP: stop_engine(); break;
        case IDC_HOTKEY:
            g_capture_hotkey = true;
            SetFocus(hwnd);
            set_status(L"請按新的中止熱鍵…");
            break;
        case IDC_SAVE: {
            char buf[32];
            int sel = ListView_GetNextItem(g_list, -1, LVNI_SELECTED);
            std::snprintf(buf, sizeof(buf), "%d", sel < 0 ? 0 : sel);
            ini_set("Elf", "selected_index", buf);
            set_status(L"保存設置成功！");
            break;
        }
        case IDC_RESTORE:
            ListView_SetItemState(g_list, 0, LVIS_SELECTED, LVIS_SELECTED);
            break;
        case IDC_SET_SAVE: save_settings(hwnd); break;
        case IDC_SET_DEF:
            ini_set("Elf", "hotkey_mode", "0");
            ini_set("Elf", "priority", "2");
            ini_set("Elf", "sound_tip", "1");
            ini_set("Elf", "boot_run", "0");
            set_status(L"已恢復默認設置");
            break;
        case IDC_NOAUTO:
            g_auto_secs = 0;
            KillTimer(hwnd, 3);
            set_status(L"已取消自動執行");
            break;
        case 1032: show_page(1); break;
        }
        return 0;
    }
    case WM_DESTROY: {
        NOTIFYICONDATAW nid = {};
        nid.cbSize = sizeof(nid);
        nid.hWnd = hwnd;
        nid.uID = 1;
        Shell_NotifyIconW(NIM_DELETE, &nid);
        stop_engine();
        PostQuitMessage(0);
        return 0;
    }
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

int WINAPI WinMain(HINSTANCE inst, HINSTANCE, LPSTR, int show) {
    // List46: DPI awareness so 125%/150% displays scale layout+font
    // together instead of bitmap-stretching (which clipped text).
    {
        HMODULE u32 = GetModuleHandleA("user32.dll");
        typedef BOOL(WINAPI * SetCtxFn)(HANDLE);
        SetCtxFn set_ctx = u32 ? (SetCtxFn)GetProcAddress(
                                     u32, "SetProcessDpiAwarenessContext")
                               : nullptr;
        if (!set_ctx || !set_ctx((HANDLE)-4))  // PER_MONITOR_AWARE_V2
            SetProcessDPIAware();
        HDC dc = GetDC(nullptr);
        if (dc) {
            int dpi = GetDeviceCaps(dc, LOGPIXELSX);
            if (dpi >= 72 && dpi <= 384) g_scale = dpi / 96.0;
            ReleaseDC(nullptr, dc);
        }
    }
    int argc = 0;
    LPWSTR* argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    if (argv && argc > 1 && argv[1][0]) {
        g_dir_w = argv[1];
        while (!g_dir_w.empty() && g_dir_w.back() == L' ')
            g_dir_w.pop_back();
    } else {
        wchar_t buf[MAX_PATH];
        GetModuleFileNameW(nullptr, buf, MAX_PATH);
        wchar_t* slash = std::wcsrchr(buf, L'\\');
        if (slash) *slash = 0;
        g_dir_w = buf;
    }
    if (argv) LocalFree(argv);
    g_dir = narrow(g_dir_w);
    int auto_run = ini_int("Elf", "auto_run_enabled", -1);
    if (auto_run < 0) auto_run = ini_int("BuildInfo", "AutoRun", 0);
    int auto_secs = ini_int("Elf", "auto_run_seconds", -1);
    if (auto_secs < 0) auto_secs = ini_int("BuildInfo", "AutoRunTime", 0);
    if (auto_secs < 0) auto_secs = 0;
    if (auto_secs > 3600) auto_secs = 3600;
    g_auto_secs = auto_run ? auto_secs : 0;
    g_end_vk = ini_int("Elf", "stop_hotkey", 0);
    if (!g_end_vk) g_end_vk = ini_int("BuildInfo", "EndHotkey", 123);
    g_end_mod = ini_int("Elf", "stop_hotkey_mod", -1);
    if (g_end_mod < 0) g_end_mod = ini_int("BuildInfo", "EndHotkeyMod", 0);
    std::string title = ini_get("Elf", "elf_title", "");
    if (title.empty()) title = ini_get("BuildInfo", "MainWndTitle", "");
    // DIALOG 102 default title when no custom MainWndTitle.
    g_title = title.empty()
        ? widen("\xe6\x8c\x89\xe9\x8d\xb5\xe5\xb0\x8f\xe7\xb2\xbe\xe9\x9d\x88 "
                "\xe2\x80\x95 \xe6\x9c\xac\xe8\xbb\x9f\xe9\xab\x94\xe7\x94\xb1"
                "\xe6\x8c\x89\xe9\x8d\xb5\xe7\xb2\xbe\xe9\x9d\x88\xe7\x94\x9f"
                "\xe6\x88\x90 www.anjian.com")
        : widen(title);

    INITCOMMONCONTROLSEX icc = {sizeof(icc), ICC_BAR_CLASSES | ICC_LISTVIEW_CLASSES};
    InitCommonControlsEx(&icc);
    WNDCLASSW wc = {};
    wc.lpfnWndProc = wnd_proc;
    wc.hInstance = inst;
    wc.hIcon = LoadIconW(inst, MAKEINTRESOURCEW(128));
    wc.hCursor = LoadCursorW(nullptr, MAKEINTRESOURCEW(32512));
    wc.hbrBackground = (HBRUSH)(COLOR_BTNFACE + 1);
    wc.lpszClassName = L"QMElfRunnerWnd";
    RegisterClassW(&wc);
    RECT rc = {0, 0, DX(421), DY(282)};  // List46 footer room
    AdjustWindowRect(&rc, WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU |
                              WS_MINIMIZEBOX,
                     FALSE);
    HWND hwnd = CreateWindowExW(
        0, wc.lpszClassName, g_title.c_str(),
        WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX,
        CW_USEDEFAULT, CW_USEDEFAULT, rc.right - rc.left,
        rc.bottom - rc.top, nullptr, nullptr, inst, nullptr);
    UINT mods = MOD_NOREPEAT;
    if (g_end_mod & 1) mods |= MOD_ALT;
    if (g_end_mod & 2) mods |= MOD_CONTROL;
    if (g_end_mod & 4) mods |= MOD_SHIFT;
    if (g_end_mod & 8) mods |= MOD_WIN;
    if (g_end_vk) RegisterHotKey(hwnd, 1, mods, (UINT)g_end_vk);
    // List28 shield: original template embeds ShieldModule and
    // asks at runtime (STRING 62003). ini shield_ask/shield_default
    // are remake additions (maker option, user spec).
    {
        int ask = ini_int("Elf", "shield_ask", 1);
        int def = ini_int("Elf", "shield_default", 0);
        bool want = def != 0;
        if (ask) {
            int r = MessageBoxW(
                hwnd,
                // List33: template STRING 62003 full text.
                L"打開神盾功能可以保護本程式不被其他軟體破壞，"
                L"但可能會導致死機，您是否需要立刻打開神盾功能？",
                L"按鍵小精靈 - 神盾", MB_YESNO | MB_ICONQUESTION);
            want = (r == IDYES);
        }
        if (want) {
            g_shield = true;
            // User-mode degradation disclosed: helper watchdog/DACL.
            // List38: helper may sit beside exe (native folder opened
            // directly) or in native subdir; missing helper or DACL
            // failure downgrades with a plain message, not an
            // admin-account error scare.
            const wchar_t* cands[2] = {L"\\qm_helper.exe",
                                       L"\\native\\qm_helper.exe"};
            std::wstring helper;
            for (int i = 0; i < 2; i++) {
                std::wstring c = g_dir_w + cands[i];
                if (GetFileAttributesW(c.c_str()) !=
                    INVALID_FILE_ATTRIBUTES) { helper = c; break; }
            }
            if (helper.empty()) {
                set_status(L"\u795e\u76fe helper \u672a\u627e\u5230\uff0c\u5df2\u4ee5\u4e00\u822c\u6a21\u5f0f\u904b\u884c\uff08\u7528\u6236\u614b\u964d\u7d1a\uff09");
            } else {
                wchar_t cmd[8192];
                std::swprintf(cmd, 8192, L"\"%s\" dacl %lu",
                              helper.c_str(),
                              (unsigned long)GetCurrentProcessId());
                STARTUPINFOW si = {}; si.cb = sizeof(si);
                PROCESS_INFORMATION pi = {};
                if (CreateProcessW(nullptr, cmd, nullptr, nullptr, FALSE,
                                   CREATE_NO_WINDOW, nullptr,
                                   g_dir_w.c_str(), &si, &pi)) {
                    DWORD code = 1;
                    if (WaitForSingleObject(pi.hProcess, 3000) ==
                        WAIT_OBJECT_0)
                        GetExitCodeProcess(pi.hProcess, &code);
                    CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
                    set_status(code == 0
                        ? L"\u795e\u76fe\u5df2\u555f\u52d5\uff08\u7528\u6236\u614b\u964d\u7d1a\uff09"
                        : L"\u795e\u76fe\u555f\u52d5\u5931\u6557\uff0c\u5df2\u4ee5\u4e00\u822c\u6a21\u5f0f\u904b\u884c\uff08\u53ef\u80fd\u9700\u7ba1\u7406\u54e1\u6b0a\u9650\uff09");
                } else {
                    set_status(L"\u795e\u76fe\u555f\u52d5\u5931\u6557\uff0c\u5df2\u4ee5\u4e00\u822c\u6a21\u5f0f\u904b\u884c");
                }
            }
        }
    }
    ShowWindow(hwnd, show);
    if (auto_run && auto_secs == 0) launch_engine();
    MSG msg;
    while (GetMessageW(&msg, nullptr, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    if (g_end_vk) UnregisterHotKey(hwnd, 1);
    return 0;
}
