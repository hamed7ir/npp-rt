// This file is part of Notepad++ RT, a port of Notepad++ to ARM32 Windows (Windows RT 8.1, Windows 10 ARM32).
// GPL-3.0-or-later, like Notepad++. See NppRtCrash.h.

#include "NppRtCrash.h"
#include "Parameters.h"

#include <windows.h>
#include <dbghelp.h>
#include <shlwapi.h>
#include <cstdio>
#include <cstring>

namespace NppRtCrash
{
	struct Last
	{
		EXCEPTION_RECORD rec{};
		CONTEXT ctx{};
		bool valid = false;
	};
	static thread_local Last t_last;

	static LONG CALLBACK onException(EXCEPTION_POINTERS* ep)
	{
		if (ep && ep->ExceptionRecord && ep->ContextRecord)
		{
			const DWORD code = ep->ExceptionRecord->ExceptionCode;
			// not the debug output and thread name "exceptions"
			if (code != DBG_PRINTEXCEPTION_C && code != 0x4001000A && code != 0x406D1388)
			{
				t_last.rec = *ep->ExceptionRecord;
				t_last.rec.ExceptionRecord = nullptr;
				t_last.ctx = *ep->ContextRecord;
				t_last.valid = true;
			}
		}
		return EXCEPTION_CONTINUE_SEARCH;
	}

	// the structured exception crashFilter took: call() then throws Crashed, which onException records over t_last
	static thread_local Last t_crash;

	LONG crashFilter(const EXCEPTION_POINTERS* ep)
	{
		const DWORD code = ep && ep->ExceptionRecord ? ep->ExceptionRecord->ExceptionCode : 0;
		if (code == 0xE06D7363 || code == EXCEPTION_BREAKPOINT || code == EXCEPTION_SINGLE_STEP ||
			code == EXCEPTION_STACK_OVERFLOW || code == DBG_PRINTEXCEPTION_C || code == 0x4001000A || code == 0x406D1388)
			return EXCEPTION_CONTINUE_SEARCH;
		if (ep->ContextRecord)
		{
			t_crash.rec = *ep->ExceptionRecord;
			t_crash.rec.ExceptionRecord = nullptr;
			t_crash.ctx = *ep->ContextRecord;   // still the faulting context: the stack is not unwound yet
			t_crash.valid = true;
		}
		return EXCEPTION_EXECUTE_HANDLER;
	}

	void init()
	{
		static bool done = false;
		if (!done)
		{
			done = true;
			::AddVectoredExceptionHandler(0, onException);
		}
	}

	static bool readable(const void* p, size_t n)
	{
		MEMORY_BASIC_INFORMATION mbi{};
		if (!p || !::VirtualQuery(p, &mbi, sizeof(mbi)) || mbi.State != MEM_COMMIT)
			return false;
		if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD))
			return false;
		const char* end = static_cast<const char*>(mbi.BaseAddress) + mbi.RegionSize;
		return static_cast<const char*>(p) + n <= end;
	}

	// a C++ exception (0xE06D7363): the mangled name of its type, from the throw information (image relative on
	// ARM32 and x64: ExceptionInformation[3] is the image base). Every pointer is checked before it is read.
	static bool cppTypeName(const EXCEPTION_RECORD& r, char* out, size_t outSize)
	{
		if (r.ExceptionCode != 0xE06D7363 || r.NumberParameters < 3 || outSize < 2)
			return false;
		const bool rel = r.NumberParameters >= 4 && r.ExceptionInformation[3] != 0;
		const char* base = rel ? reinterpret_cast<const char*>(r.ExceptionInformation[3]) : nullptr;
		auto at = [&](int v) -> const char* { return rel ? base + v : reinterpret_cast<const char*>(static_cast<ULONG_PTR>(static_cast<unsigned>(v))); };
		const int* throwInfo = reinterpret_cast<const int*>(r.ExceptionInformation[2]);
		if (!readable(throwInfo, 4 * sizeof(int)))
			return false;
		const int* cta = reinterpret_cast<const int*>(at(throwInfo[3]));   // CatchableTypeArray
		if (!readable(cta, 2 * sizeof(int)) || cta[0] < 1)
			return false;
		const int* ct = reinterpret_cast<const int*>(at(cta[1]));          // the first CatchableType: the thrown type
		if (!readable(ct, 2 * sizeof(int)))
			return false;
		const char* td = at(ct[1]);                                         // TypeDescriptor: vftable, spare, name
		const char* name = td + 2 * sizeof(void*);
		if (!readable(name, 1))
			return false;
		size_t i = 0;
		for (; i + 1 < outSize && readable(name + i, 1) && name[i]; ++i)
			out[i] = name[i];
		out[i] = 0;
		return i > 0;
	}

	// a thrown string (char*, wchar_t*, as jN throws them): its text
	static std::wstring thrownString(const EXCEPTION_RECORD& r, const char* type)
	{
		const size_t n = std::strlen(type);
		if (n < 4 || type[0] != '.' || type[1] != 'P')
			return {};
		const bool wide = type[n - 2] == '_' && type[n - 1] == 'W';
		const bool narrow = type[n - 1] == 'D';
		const void* const* obj = reinterpret_cast<const void* const*>(r.ExceptionInformation[1]);
		if ((!wide && !narrow) || !readable(obj, sizeof(void*)))
			return {};
		std::wstring s;
		if (wide)
			for (const wchar_t* p = static_cast<const wchar_t*>(*obj); s.size() < 200 && readable(p, sizeof(wchar_t)) && *p; ++p)
				s += *p;
		else
			for (const char* p = static_cast<const char*>(*obj); s.size() < 200 && readable(p, 1) && *p; ++p)
				s += static_cast<wchar_t>(static_cast<unsigned char>(*p));
		return s;
	}

	std::wstring describeAndDump(const wchar_t* pluginName)
	{
		Last& last = t_crash.valid ? t_crash : t_last;   // a crash that call() caught wins over its Crashed throw
		if (!last.valid)
			return {};
		t_crash.valid = false;
		t_last.valid = false;
		const EXCEPTION_RECORD& r = last.rec;
		wchar_t line[512];
		swprintf(line, 512, L"\r\n\r\nexception 0x%08lX", static_cast<unsigned long>(r.ExceptionCode));
		std::wstring text = line;
		char type[160];
		if (cppTypeName(r, type, sizeof(type)))
		{
			text += L", C++ type ";
			for (const char* p = type; *p; ++p)
				text += static_cast<wchar_t>(static_cast<unsigned char>(*p));
			const std::wstring s = thrownString(r, type);
			if (!s.empty())
				text += L": \"" + s + L"\"";
		}
		else
		{
			HMODULE mod = nullptr;
			wchar_t path[MAX_PATH] = {};
			if (::GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
				static_cast<LPCWSTR>(r.ExceptionAddress), &mod) && ::GetModuleFileNameW(mod, path, MAX_PATH))
			{
				swprintf(line, 512, L" in %s+0x%IX", ::PathFindFileNameW(path),
					static_cast<ULONG_PTR>(static_cast<const char*>(r.ExceptionAddress) - reinterpret_cast<const char*>(mod)));
				text += line;
			}
		}

		// the minidump of that moment
		using WriteDump = BOOL (WINAPI*)(HANDLE, DWORD, HANDLE, MINIDUMP_TYPE, PMINIDUMP_EXCEPTION_INFORMATION,
			PMINIDUMP_USER_STREAM_INFORMATION, PMINIDUMP_CALLBACK_INFORMATION);
		HMODULE dbghelp = ::LoadLibraryW(L"dbghelp.dll");
		const auto writeDump = dbghelp ? reinterpret_cast<WriteDump>(::GetProcAddress(dbghelp, "MiniDumpWriteDump")) : nullptr;
		if (writeDump)
		{
			std::wstring dir = NppParameters::getInstance().getUserPath() + L"\\dumps";
			::CreateDirectoryW(dir.c_str(), nullptr);
			SYSTEMTIME st{};
			::GetLocalTime(&st);
			wchar_t file[MAX_PATH];
			swprintf(file, MAX_PATH, L"%s\\%s-%04u%02u%02u-%02u%02u%02u.dmp", dir.c_str(), pluginName, st.wYear, st.wMonth,
				st.wDay, st.wHour, st.wMinute, st.wSecond);
			HANDLE h = ::CreateFileW(file, GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
			if (h != INVALID_HANDLE_VALUE)
			{
				EXCEPTION_POINTERS ep{ &last.rec, &last.ctx };
				MINIDUMP_EXCEPTION_INFORMATION mei{ ::GetCurrentThreadId(), &ep, FALSE };
				const BOOL ok = writeDump(::GetCurrentProcess(), ::GetCurrentProcessId(), h,
					static_cast<MINIDUMP_TYPE>(MiniDumpWithIndirectlyReferencedMemory | MiniDumpWithThreadInfo), &mei, nullptr, nullptr);
				::CloseHandle(h);
				if (ok)
					text += std::wstring(L"\r\ndump: ") + file;
			}
		}
		return text;
	}

	static thread_local int t_busy = 0;
	static thread_local HWND t_closeLater = nullptr;

	Busy::Busy()
	{
		++t_busy;
	}

	Busy::~Busy()
	{
		if (--t_busy == 0 && t_closeLater)
		{
			const HWND h = t_closeLater;
			t_closeLater = nullptr;
			::PostMessage(h, WM_CLOSE, 0, 0);
		}
	}

	bool busy()
	{
		return t_busy > 0;
	}

	void closeLater(HWND hwnd)
	{
		t_closeLater = hwnd;
	}
}
