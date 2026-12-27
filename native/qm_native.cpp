/* qm_native.dll - native acceleration + background capture/input acceleration (list 29).
   Clean-room implementation using public Win32 APIs only.
   Background capture: PrintWindow (PW_RENDERFULLCONTENT) with
   BitBlt fallback; background input: PostMessage; these are the
   public-API limits - DirectX/anti-cheat games may not respond
   (disclosed, needs real-device testing). Acceleration of original Bkgnd behavior only. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

extern "C" {

__declspec(dllexport) int qm_native_version(void) { return 30; }

/* Find first pixel matching BGR target within tolerance.
   data: BGR bytes top-down, w*h. direction 0 fwd, 1 reverse.
   Returns 1 and sets *ox,*oy; else 0. */
__declspec(dllexport) int qm_find_color(const unsigned char *data,
    int w, int h, int x1, int y1, int x2, int y2,
    int tb, int tg, int tr, int tol, int direction,
    int *ox, int *oy) {
    if (!data || w <= 0 || h <= 0) return 0;
    if (x1 < 0) x1 = 0; if (y1 < 0) y1 = 0;
    if (x2 >= w) x2 = w - 1; if (y2 >= h) y2 = h - 1;
    for (int yi = 0; yi <= y2 - y1; yi++) {
        int y = direction == 1 ? y2 - yi : y1 + yi;
        const unsigned char *row = data + (size_t)y * w * 3;
        for (int xi = 0; xi <= x2 - x1; xi++) {
            int x = direction == 1 ? x2 - xi : x1 + xi;
            const unsigned char *p = row + (size_t)x * 3;
            if (abs(p[0] - tb) <= tol && abs(p[1] - tg) <= tol &&
                abs(p[2] - tr) <= tol) { *ox = x; *oy = y; return 1; }
        }
    }
    return 0;
}

/* Template match. screen/tpl BGR; alpha (tpl w*h, may be NULL);
   list30 original semantics: transparent = four corners same color;
   bad pixel = sum abs diff >= 24; tol param = allowed bad pixels. */
__declspec(dllexport) int qm_find_pic(const unsigned char *screen,
    int sw, int sh, int x1, int y1, int x2, int y2,
    const unsigned char *tpl, int pw, int ph,
    const unsigned char *alpha, int tol, int direction,
    int *ox, int *oy) {
    if (!screen || !tpl || pw <= 0 || ph <= 0) return 0;
    int minox = x1 < 0 ? 0 : x1, minoy = y1 < 0 ? 0 : y1;
    /* list30: strict < candidate range (original ColorEx FindPic) */
    int maxox = sw - pw; if (maxox > x2 - pw + 1) maxox = x2 - pw + 1;
    int maxoy = sh - ph; if (maxoy > y2 - ph + 1) maxoy = y2 - ph + 1;
    maxox--; maxoy--;
    if (maxox < minox || maxoy < minoy) return 0;
    /* anchor: first non-transparent template pixel for fast reject */
    const unsigned char *c0 = tpl, *c1 = tpl + (size_t)(pw-1)*3;
    const unsigned char *c2 = tpl + (size_t)(ph-1)*pw*3;
    const unsigned char *c3 = tpl + (size_t)(ph*pw-1)*3;
    int has_trans = !memcmp(c0,c1,3) && !memcmp(c0,c2,3) && !memcmp(c0,c3,3);
    int ax = -1, ay = -1;
    for (int i = 0; i < pw * ph && ax < 0; i++) {
        if (alpha && alpha[i] == 0) continue;
        const unsigned char *p = tpl + (size_t)i * 3;
        if (has_trans && !memcmp(p, c0, 3)) continue;
        ax = i % pw; ay = i / pw;
    }
    if (ax < 0) return 0;
    const unsigned char *ap = tpl + ((size_t)ay * pw + ax) * 3;
    for (int yi = 0; yi <= maxoy - minoy; yi++) {
        int oy0 = direction == 1 ? maxoy - yi : minoy + yi;
        for (int xi = 0; xi <= maxox - minox; xi++) {
            int ox0 = direction == 1 ? maxox - xi : minox + xi;
            const unsigned char *sp = screen +
                ((size_t)(oy0 + ay) * sw + ox0 + ax) * 3;
            (void)sp; (void)ap;
            int ok = 1; int bad = 0;
            for (int ty = 0; ty < ph && ok; ty++) {
                const unsigned char *srow = screen +
                    ((size_t)(oy0 + ty) * sw + ox0) * 3;
                const unsigned char *trow = tpl + (size_t)ty * pw * 3;
                for (int tx = 0; tx < pw; tx++) {
                    if (alpha && alpha[ty * pw + tx] == 0) continue;
                    const unsigned char *tp = trow + (size_t)tx * 3;
                    if (has_trans && !memcmp(tp, c0, 3)) continue;
                    const unsigned char *s = srow + (size_t)tx * 3;
                    if (abs(s[0]-tp[0]) + abs(s[1]-tp[1]) +
                        abs(s[2]-tp[2]) >= 24) {
                        if (++bad > tol) { ok = 0; break; }
                    }
                }
            }
            if (ok) { *ox = ox0; *oy = oy0; return 1; }
        }
    }
    return 0;
}

/* Background capture of a window client area into BGR top-down.
   Returns 1 on success; *ow/*oh set to client size. Buffer must
   hold w*h*3 (query size first with out=NULL). */
__declspec(dllexport) int qm_capture_window(HWND hwnd,
    unsigned char *out, int *ow, int *oh) {
    if (!hwnd || !IsWindow(hwnd)) return 0;
    RECT rc; if (!GetClientRect(hwnd, &rc)) return 0;
    int w = rc.right - rc.left, h = rc.bottom - rc.top;
    if (w <= 0 || h <= 0) return 0;
    *ow = w; *oh = h;
    if (!out) return 1;
    HDC dc = GetDC(hwnd);
    HDC mem = CreateCompatibleDC(dc);
    HBITMAP bmp = CreateCompatibleBitmap(dc, w, h);
    HGDIOBJ old = SelectObject(mem, bmp);
    BOOL ok = PrintWindow(hwnd, mem, 0x00000002 /*PW_RENDERFULLCONTENT*/);
    if (!ok) ok = BitBlt(mem, 0, 0, w, h, dc, 0, 0, SRCCOPY);
    int ret = 0;
    if (ok) {
        BITMAPINFO bi; memset(&bi, 0, sizeof(bi));
        bi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
        bi.bmiHeader.biWidth = w; bi.bmiHeader.biHeight = -h;
        bi.bmiHeader.biPlanes = 1; bi.bmiHeader.biBitCount = 24;
        bi.bmiHeader.biCompression = BI_RGB;
        int stride = ((w * 3 + 3) / 4) * 4;
        unsigned char *tmp = (unsigned char *)malloc((size_t)stride * h);
        if (tmp && GetDIBits(mem, bmp, 0, h, tmp, &bi,
                             DIB_RGB_COLORS) == h) {
            for (int y = 0; y < h; y++)
                memcpy(out + (size_t)y * w * 3,
                       tmp + (size_t)y * stride, (size_t)w * 3);
            ret = 1;
        }
        free(tmp);
    }
    SelectObject(mem, old); DeleteObject(bmp);
    DeleteDC(mem); ReleaseDC(hwnd, dc);
    return ret;
}

__declspec(dllexport) int qm_post_mouse(HWND hwnd, int msg,
    int x, int y, int buttons) {
    if (!hwnd || !IsWindow(hwnd)) return 0;
    LPARAM lp = MAKELPARAM(x, y);
    return PostMessageW(hwnd, msg, (WPARAM)buttons, lp) ? 1 : 0;
}

__declspec(dllexport) int qm_post_key(HWND hwnd, int vk, int down) {
    if (!hwnd || !IsWindow(hwnd)) return 0;
    UINT scan = MapVirtualKeyW(vk, MAPVK_VK_TO_VSC);
    LPARAM lp = 1 | (LPARAM)(scan << 16);
    if (!down) lp |= (1 << 30) | (1 << 31);
    return PostMessageW(hwnd, down ? WM_KEYDOWN : WM_KEYUP,
                        (WPARAM)vk, lp) ? 1 : 0;
}

__declspec(dllexport) int qm_post_text(HWND hwnd, const wchar_t *text) {
    if (!hwnd || !IsWindow(hwnd) || !text) return 0;
    int n = 0;
    for (const wchar_t *p = text; *p; p++)
        if (PostMessageW(hwnd, WM_CHAR, (WPARAM)*p, 1)) n++;
    return n;
}

/* Hardware-style simulation via SendInput scan codes + absolute
   mouse coordinates. Still user-mode: true hardware needs a
   driver (disclosed degradation). */
__declspec(dllexport) int qm_send_key_scan(int vk, int down) {
    INPUT in; memset(&in, 0, sizeof(in));
    in.type = INPUT_KEYBOARD;
    in.ki.wScan = (WORD)MapVirtualKeyW(vk, MAPVK_VK_TO_VSC);
    in.ki.dwFlags = KEYEVENTF_SCANCODE | (down ? 0 : KEYEVENTF_KEYUP);
    if (vk >= 0x21 && vk <= 0x2E || vk == VK_RCONTROL ||
        vk == VK_RMENU || vk == VK_LWIN || vk == VK_RWIN)
        in.ki.dwFlags |= KEYEVENTF_EXTENDEDKEY;
    return SendInput(1, &in, sizeof(in)) == 1 ? 1 : 0;
}

__declspec(dllexport) int qm_send_mouse_abs(int x, int y, int flags) {
    int sw = GetSystemMetrics(SM_CXSCREEN);
    int sh = GetSystemMetrics(SM_CYSCREEN);
    if (sw <= 1 || sh <= 1) return 0;
    INPUT in; memset(&in, 0, sizeof(in));
    in.type = INPUT_MOUSE;
    in.mi.dx = (LONG)((double)x * 65535.0 / (sw - 1));
    in.mi.dy = (LONG)((double)y * 65535.0 / (sh - 1));
    in.mi.dwFlags = MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_MOVE | flags;
    return SendInput(1, &in, sizeof(in)) == 1 ? 1 : 0;
}

/* Enumerate top-level windows: writes hwnds (as int64) whose title
   contains needle (UTF-8, empty = all visible). Returns count. */
struct EnumCtx { wchar_t needle[256]; long long *out; int cap, n; };
static BOOL CALLBACK enum_cb(HWND hwnd, LPARAM lp) {
    EnumCtx *c = (EnumCtx *)lp;
    if (!IsWindowVisible(hwnd)) return TRUE;
    if (c->needle[0]) {
        wchar_t title[512];
        GetWindowTextW(hwnd, title, 512);
        if (!wcsstr(title, c->needle)) return TRUE;
    }
    if (c->n < c->cap) c->out[c->n] = (long long)(INT_PTR)hwnd;
    c->n++;
    return TRUE;
}
__declspec(dllexport) int qm_enum_windows(const char *needle_utf8,
    long long *out, int cap) {
    EnumCtx c; memset(&c, 0, sizeof(c));
    c.out = out; c.cap = cap;
    if (needle_utf8)
        MultiByteToWideChar(CP_UTF8, 0, needle_utf8, -1,
                            c.needle, 256);
    EnumWindows(enum_cb, (LPARAM)&c);
    return c.n;
}

} /* extern "C" */
