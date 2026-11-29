// Notepad++ RT test only (never shipped): a plugin with access violations on purpose, for patch 0008 (plugin crash
// guard). NPPRT_CRASHTEST picks where: setinfo, ready (NPPN_READY), updateui (every SCN_UPDATEUI, so a dialog storm
// unless Notepad++ RT turns the plugin off), command (its menu command), or nothing.
#include <windows.h>

struct NppData { HWND npp, sci1, sci2; };
struct ShortcutKey { bool ctrl, alt, shift; unsigned char key; };
typedef void (*PFUNCPLUGINCMD)();
struct FuncItem { wchar_t name[64]; PFUNCPLUGINCMD func; int cmdID; bool init2Check; ShortcutKey* key; };
struct SCNotification { NMHDR nmhdr; };

static wchar_t mode[32];
static bool is(const wchar_t* m) { return lstrcmpiW(mode, m) == 0; }
static void av() { volatile int* p = nullptr; *p = 1; }
static void command() { if (is(L"command")) av(); }
static FuncItem items[1] = { { L"Crash test AV", command, 0, false, nullptr } };

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID)
{
	if (reason == DLL_PROCESS_ATTACH)
		GetEnvironmentVariableW(L"NPPRT_CRASHTEST", mode, 32);
	return TRUE;
}

extern "C" __declspec(dllexport) void setInfo(NppData) { if (is(L"setinfo")) av(); }
extern "C" __declspec(dllexport) const wchar_t* getName() { return L"CrashTestAV"; }
extern "C" __declspec(dllexport) FuncItem* getFuncsArray(int* n) { *n = 1; return items; }
extern "C" __declspec(dllexport) LRESULT messageProc(UINT, WPARAM, LPARAM) { return TRUE; }
extern "C" __declspec(dllexport) BOOL isUnicode() { return TRUE; }
extern "C" __declspec(dllexport) void beNotified(SCNotification* n)
{
	if (n->nmhdr.code == 1001 && is(L"ready"))      // NPPN_READY
		av();
	if (n->nmhdr.code == 2007 && is(L"updateui"))   // SCN_UPDATEUI
		av();
}
