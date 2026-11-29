/* Notepad++ RT: Windows 10 DPI functions for plugins that call them directly (GetDpiForWindow and
   SystemParametersInfoForDpi, Windows 10 1607). Windows RT 8.1 doesn't have them, so such a plugin would not even
   load there. Linked into those plugins (recipe "win10_shim"), this object defines the import slots
   __imp_GetDpiForWindow / __imp_SystemParametersInfoForDpi, so the linker takes these instead of user32.lib:
   on Windows 10 they call the real function, on RT 8.1 they fall back to the system DPI. */
#include <windows.h>

typedef UINT (WINAPI *PFN_GETDPI)(HWND);
typedef BOOL (WINAPI *PFN_SPIDPI)(UINT, UINT, PVOID, UINT, UINT);

static FARPROC rt_user32(const char *name)
{
    HMODULE u = GetModuleHandleW(L"user32.dll");
    return u ? GetProcAddress(u, name) : NULL;
}

static UINT WINAPI rt_GetDpiForWindow(HWND hwnd)
{
    static PFN_GETDPI real;
    static int looked;
    UINT dpi = 96;
    HDC dc;
    if (!looked)
    {
        real = (PFN_GETDPI)rt_user32("GetDpiForWindow");
        looked = 1;
    }
    if (real)
        return real(hwnd);
    dc = GetDC(NULL);
    if (dc)
    {
        dpi = (UINT)GetDeviceCaps(dc, LOGPIXELSY);
        ReleaseDC(NULL, dc);
    }
    return dpi ? dpi : 96;
}

static BOOL WINAPI rt_SystemParametersInfoForDpi(UINT action, UINT param, PVOID pv, UINT winIni, UINT dpi)
{
    static PFN_SPIDPI real;
    static int looked;
    (void)dpi;
    if (!looked)
    {
        real = (PFN_SPIDPI)rt_user32("SystemParametersInfoForDpi");
        looked = 1;
    }
    if (real)
        return real(action, param, pv, winIni, dpi);
    return SystemParametersInfoW(action, param, pv, winIni);   /* the system DPI's metrics */
}

void *__imp_GetDpiForWindow = (void *)rt_GetDpiForWindow;
void *__imp_SystemParametersInfoForDpi = (void *)rt_SystemParametersInfoForDpi;
