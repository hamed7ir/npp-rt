// Notepad++ RT, instrumented plugin builds only (plugbuild.py / cmakebuild.py --variant instr): every plugin DLL has
// its own copy of the profile runtime, and this names its file
//     <notepad++ folder>\pgo\plugins-<date>-<time>-<pid>\<plugin>.profraw
// (one folder per Notepad++ run, the date and time of the process start, so all plugins of a run land together; the
// runtime writes it when the DLL unloads). NppRtPgoWrite is the early write: notepad++.exe's PGO thread calls it in
// every loaded module that has it when the trainer asks before it has to end a Notepad++ that stopped answering. That
// write goes into <plugin>-<n>.profraw and the counters start again from zero, so nothing is counted twice.
// LLVM_PROFILE_FILE, when set, wins.
#include <windows.h>
#include <cwchar>
#include <string>

extern "C" void __llvm_profile_set_filename(const char* name);
extern "C" int __llvm_profile_write_file(void);
extern "C" void __llvm_profile_reset_counters(void);

namespace
{
	std::string g_base;   // in the code page: the runtime opens narrow names
	int g_part = 0;
	bool g_ready = false;
	CRITICAL_SECTION g_lock;

	void setName()
	{
		const std::string name = g_base + (g_part ? "-" + std::to_string(g_part) : std::string()) + ".profraw";
		__llvm_profile_set_filename(name.c_str());
	}

	struct Init
	{
		Init()
		{
			if (::GetEnvironmentVariableW(L"LLVM_PROFILE_FILE", nullptr, 0) > 0)
				return;
			wchar_t exe[MAX_PATH] = {};
			::GetModuleFileNameW(nullptr, exe, MAX_PATH);   // notepad++.exe
			std::wstring dir = exe;
			dir = dir.substr(0, dir.find_last_of(L'\\')) + L"\\pgo";
			::CreateDirectoryW(dir.c_str(), nullptr);
			SYSTEMTIME st = {};
			FILETIME created = {}, exited = {}, kernel = {}, user = {}, local = {};
			if (::GetProcessTimes(::GetCurrentProcess(), &created, &exited, &kernel, &user) &&
				::FileTimeToLocalFileTime(&created, &local))
				::FileTimeToSystemTime(&local, &st);
			wchar_t run[96] = {};
			swprintf(run, 96, L"\\plugins-%04u%02u%02u-%02u%02u%02u-%lu", st.wYear, st.wMonth, st.wDay, st.wHour, st.wMinute,
				st.wSecond, ::GetCurrentProcessId());
			dir += run;
			::CreateDirectoryW(dir.c_str(), nullptr);
			HMODULE self = nullptr;
			::GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
				reinterpret_cast<LPCWSTR>(&g_part), &self);
			wchar_t dll[MAX_PATH] = {};
			::GetModuleFileNameW(self, dll, MAX_PATH);
			std::wstring name = dll;
			name = name.substr(name.find_last_of(L'\\') + 1);
			name = name.substr(0, name.find_last_of(L'.'));
			const std::wstring full = dir + L"\\" + name;
			char narrow[MAX_PATH * 2] = {};
			BOOL lossy = FALSE;
			if (::WideCharToMultiByte(CP_ACP, WC_NO_BEST_FIT_CHARS, full.c_str(), -1, narrow, sizeof narrow, nullptr, &lossy) <= 0 || lossy)
				return;   // a path the code page cannot hold: the runtime's default name stays
			g_base = narrow;
			::InitializeCriticalSection(&g_lock);
			g_ready = true;
			setName();
		}
	} g_init;
}

extern "C" __declspec(dllexport) void NppRtPgoWrite()
{
	if (!g_ready)
		return;
	::EnterCriticalSection(&g_lock);
	__llvm_profile_write_file();
	__llvm_profile_reset_counters();
	++g_part;
	setName();
	::LeaveCriticalSection(&g_lock);
}
