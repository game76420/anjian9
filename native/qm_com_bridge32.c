/* qm_com_bridge32.exe - 32-bit COM bridge (clean-room, list 29).
   Lets the 64-bit Python host call registered 32-bit COM objects
   (user-supplied components) via IDispatch.
   Protocol: stdin/stdout, one tab-separated command per line.
     CREATE\t<progid>
     CALL\t<id>\t<method>\t<refmask>\t<arg>...
     GET\t<id>\t<prop>
     SET\t<id>\t<prop>\t<arg>
     RELEASE\t<id>   QUIT
   Arg encoding: type:value, type in n/s/b/e/o; value escaped
   (\\ \t \n \r). refmask: comma list of 0-based arg indexes passed
   ByRef; updated values returned after the result.
   Reply: OK\t<result>[\t<refidx>=<arg>...]  or  ERR\t<message>
   No third-party code; only public Win32/OLE Automation APIs. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <oleauto.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#define MAX_OBJ 256
static IDispatch *g_obj[MAX_OBJ];

static void esc_print(const char *s) {
    for (; *s; s++) {
        if (*s == '\\') fputs("\\\\", stdout);
        else if (*s == '\t') fputs("\\t", stdout);
        else if (*s == '\n') fputs("\\n", stdout);
        else if (*s == '\r') fputs("\\r", stdout);
        else fputc(*s, stdout);
    }
}
static void unescape(char *s) {
    char *r = s, *w = s;
    while (*r) {
        if (*r == '\\' && r[1]) {
            r++;
            *w++ = (*r == 't') ? '\t' : (*r == 'n') ? '\n' :
                   (*r == 'r') ? '\r' : *r;
            r++;
        } else *w++ = *r++;
    }
    *w = 0;
}
static wchar_t *to_wide(const char *s) {
    int n = MultiByteToWideChar(CP_UTF8, 0, s, -1, NULL, 0);
    wchar_t *w = malloc((n + 1) * sizeof(wchar_t));
    MultiByteToWideChar(CP_UTF8, 0, s, -1, w, n + 1);
    return w;
}
static char *to_utf8(const wchar_t *w) {
    int n = WideCharToMultiByte(CP_UTF8, 0, w, -1, NULL, 0, NULL, NULL);
    char *s = malloc(n + 1);
    WideCharToMultiByte(CP_UTF8, 0, w, -1, s, n + 1, NULL, NULL);
    return s;
}
static int store_obj(IDispatch *d) {
    for (int i = 1; i < MAX_OBJ; i++)
        if (!g_obj[i]) { g_obj[i] = d; return i; }
    return 0;
}
static void print_variant(VARIANT *v) {
    VARIANT c; VariantInit(&c);
    if (v->vt == (VT_BYREF | VT_VARIANT)) v = v->pvarVal;
    switch (v->vt & VT_TYPEMASK) {
    case VT_EMPTY: case VT_NULL: fputs("e:", stdout); break;
    case VT_BSTR: {
        char *s = v->bstrVal ? to_utf8(v->bstrVal) : strdup("");
        fputs("s:", stdout); esc_print(s); free(s); break; }
    case VT_BOOL: printf("b:%d", v->boolVal ? 1 : 0); break;
    case VT_DISPATCH: case VT_UNKNOWN: {
        IDispatch *d = NULL;
        if (v->vt == VT_DISPATCH) d = v->pdispVal;
        else if (v->punkVal)
            v->punkVal->lpVtbl->QueryInterface(v->punkVal,
                &IID_IDispatch, (void **)&d);
        if (d) { d->lpVtbl->AddRef(d); printf("o:%d", store_obj(d)); }
        else fputs("e:", stdout);
        break; }
    default:
        if (SUCCEEDED(VariantChangeType(&c, v, 0, VT_R8)))
            printf("n:%.17g", c.dblVal);
        else if (SUCCEEDED(VariantChangeType(&c, v, 0, VT_BSTR))) {
            char *s = to_utf8(c.bstrVal);
            fputs("s:", stdout); esc_print(s); free(s);
        } else fputs("e:", stdout);
        VariantClear(&c);
    }
}
static void parse_arg(char *tok, VARIANT *v) {
    VariantInit(v);
    if (!tok || strlen(tok) < 2) return;
    char type = tok[0]; char *val = tok + 2; unescape(val);
    if (type == 'n') { v->vt = VT_R8; v->dblVal = atof(val); }
    else if (type == 'b') { v->vt = VT_BOOL; v->boolVal = atoi(val) ? -1 : 0; }
    else if (type == 'o') {
        int id = atoi(val);
        if (id > 0 && id < MAX_OBJ && g_obj[id]) {
            v->vt = VT_DISPATCH; v->pdispVal = g_obj[id];
            g_obj[id]->lpVtbl->AddRef(g_obj[id]);
        }
    } else if (type == 's') {
        wchar_t *w = to_wide(val);
        v->vt = VT_BSTR; v->bstrVal = SysAllocString(w); free(w);
    }
}
static void reply_err(HRESULT hr, EXCEPINFO *ex) {
    fputs("ERR\t", stdout);
    if (ex && ex->bstrDescription) {
        char *s = to_utf8(ex->bstrDescription);
        esc_print(s); free(s);
    } else printf("COM error 0x%08lX", (unsigned long)hr);
    fputc('\n', stdout); fflush(stdout);
    if (ex) { SysFreeString(ex->bstrSource);
              SysFreeString(ex->bstrDescription);
              SysFreeString(ex->bstrHelpFile); }
}
static HRESULT invoke(IDispatch *d, const char *name, WORD flags,
                      VARIANT *args, int argc, VARIANT *result,
                      EXCEPINFO *ex) {
    wchar_t *w = to_wide(name); DISPID dispid = 0;
    HRESULT hr = d->lpVtbl->GetIDsOfNames(d, &IID_NULL, &w, 1,
                                          LOCALE_USER_DEFAULT, &dispid);
    free(w);
    if (FAILED(hr)) return hr;
    /* DISPPARAMS args are in reverse order */
    VARIANT *rev = malloc(sizeof(VARIANT) * (argc ? argc : 1));
    for (int i = 0; i < argc; i++) rev[i] = args[argc - 1 - i];
    DISPPARAMS dp; memset(&dp, 0, sizeof(dp));
    dp.rgvarg = rev; dp.cArgs = argc;
    DISPID putid = DISPID_PROPERTYPUT;
    if (flags & (DISPATCH_PROPERTYPUT | DISPATCH_PROPERTYPUTREF)) {
        dp.rgdispidNamedArgs = &putid; dp.cNamedArgs = 1;
    }
    UINT argerr = 0;
    hr = d->lpVtbl->Invoke(d, dispid, &IID_NULL, LOCALE_USER_DEFAULT,
                           flags, &dp, result, ex, &argerr);
    free(rev);
    return hr;
}

int main(void) {
    CoInitializeEx(NULL, COINIT_APARTMENTTHREADED);
    setvbuf(stdout, NULL, _IONBF, 0);
    static char line[1 << 20];
    while (fgets(line, sizeof(line), stdin)) {
        line[strcspn(line, "\r\n")] = 0;
        if (!line[0]) continue;
        char *fields[512]; int nf = 0;
        char *save = NULL;
        for (char *t = strtok_r(line, "\t", &save);
             t && nf < 512; t = strtok_r(NULL, "\t", &save))
            fields[nf++] = t;
        if (!nf) continue;
        if (!strcmp(fields[0], "QUIT")) break;
        if (!strcmp(fields[0], "CREATE") && nf >= 2) {
            unescape(fields[1]);
            wchar_t *w = to_wide(fields[1]); CLSID clsid;
            HRESULT hr = CLSIDFromProgID(w, &clsid); free(w);
            IDispatch *d = NULL;
            if (SUCCEEDED(hr))
                hr = CoCreateInstance(&clsid, NULL, CLSCTX_ALL,
                                      &IID_IDispatch, (void **)&d);
            if (FAILED(hr) || !d) { reply_err(hr, NULL); continue; }
            printf("OK\to:%d\n", store_obj(d)); fflush(stdout);
            continue;
        }
        if (!strcmp(fields[0], "RELEASE") && nf >= 2) {
            int id = atoi(fields[1]);
            if (id > 0 && id < MAX_OBJ && g_obj[id]) {
                g_obj[id]->lpVtbl->Release(g_obj[id]); g_obj[id] = NULL;
            }
            puts("OK\te:"); fflush(stdout); continue;
        }
        if (nf < 3) { puts("ERR\tbad command"); fflush(stdout); continue; }
        int id = atoi(fields[1]);
        if (id <= 0 || id >= MAX_OBJ || !g_obj[id]) {
            puts("ERR\tinvalid object id"); fflush(stdout); continue;
        }
        IDispatch *d = g_obj[id];
        unescape(fields[2]);
        VARIANT result; VariantInit(&result);
        EXCEPINFO ex; memset(&ex, 0, sizeof(ex));
        HRESULT hr;
        if (!strcmp(fields[0], "GET")) {
            hr = invoke(d, fields[2], DISPATCH_PROPERTYGET,
                        NULL, 0, &result, &ex);
            if (FAILED(hr)) /* parameterless method fallback */
                hr = invoke(d, fields[2], DISPATCH_METHOD,
                            NULL, 0, &result, &ex);
            if (FAILED(hr)) { reply_err(hr, &ex); continue; }
            fputs("OK\t", stdout); print_variant(&result);
            fputc('\n', stdout); fflush(stdout);
            VariantClear(&result);
        } else if (!strcmp(fields[0], "SET") && nf >= 4) {
            VARIANT v; parse_arg(fields[3], &v);
            hr = invoke(d, fields[2], DISPATCH_PROPERTYPUT,
                        &v, 1, NULL, &ex);
            if (FAILED(hr))
                hr = invoke(d, fields[2], DISPATCH_PROPERTYPUTREF,
                            &v, 1, NULL, &ex);
            VariantClear(&v);
            if (FAILED(hr)) { reply_err(hr, &ex); continue; }
            puts("OK\te:"); fflush(stdout);
        } else if (!strcmp(fields[0], "CALL") && nf >= 4) {
            int argc = nf - 4;
            int refidx[128]; int nref = 0;
            if (strcmp(fields[3], "-")) {
                char *s2 = NULL;
                for (char *t = strtok_r(fields[3], ",", &s2);
                     t && nref < 128; t = strtok_r(NULL, ",", &s2))
                    refidx[nref++] = atoi(t);
            }
            VARIANT *args = calloc(argc ? argc : 1, sizeof(VARIANT));
            VARIANT *holders = calloc(argc ? argc : 1, sizeof(VARIANT));
            for (int i = 0; i < argc; i++) {
                parse_arg(fields[4 + i], &holders[i]);
                int isref = 0;
                for (int j = 0; j < nref; j++)
                    if (refidx[j] == i) isref = 1;
                if (isref) {
                    args[i].vt = VT_BYREF | VT_VARIANT;
                    args[i].pvarVal = &holders[i];
                } else args[i] = holders[i];
            }
            hr = invoke(d, fields[2], DISPATCH_METHOD,
                        args, argc, &result, &ex);
            if (FAILED(hr) && argc == 0)
                hr = invoke(d, fields[2], DISPATCH_PROPERTYGET,
                            NULL, 0, &result, &ex);
            if (FAILED(hr)) {
                reply_err(hr, &ex);
            } else {
                fputs("OK\t", stdout); print_variant(&result);
                for (int j = 0; j < nref; j++) {
                    int i = refidx[j];
                    if (i >= 0 && i < argc) {
                        printf("\t%d=", i);
                        print_variant(&holders[i]);
                    }
                }
                fputc('\n', stdout); fflush(stdout);
            }
            VariantClear(&result);
            for (int i = 0; i < argc; i++) VariantClear(&holders[i]);
            free(args); free(holders);
        } else { puts("ERR\tunknown command"); fflush(stdout); }
    }
    for (int i = 1; i < MAX_OBJ; i++)
        if (g_obj[i]) g_obj[i]->lpVtbl->Release(g_obj[i]);
    CoUninitialize();
    return 0;
}
