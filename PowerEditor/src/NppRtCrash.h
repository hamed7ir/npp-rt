// This file is part of Notepad++ RT, a port of Notepad++ to ARM32 Windows (Windows RT 8.1, Windows 10 ARM32).
// GPL-3.0-or-later, like Notepad++.
//
// When a plugin's exception reaches Notepad++ ("Plugin Crash", "Plugin Exception"), nothing showed what it was.
// init() starts keeping a copy of the last exception of each thread; describeAndDump() names that exception for the
// message (code, the C++ type from its throw information, a thrown string) and writes a minidump of that moment into
// <settings folder>\dumps.
//
// call() runs a call into a plugin. A structured exception in it (an access violation ...) throws Crashed instead of
// ending Notepad++: with /EHsc, catch (...) never sees those (upstream neither), so one crashing plugin closed the whole
// program (kit 9: NWScript-Npp in setInfo). C++ exceptions reach the caller's catch as before.
//
// Busy marks a plugin call or a notification to all plugins in progress (0012). A close that comes then waits
// (closeLater) and is posted again when the last one ends: a plugin's dialog, or a plugin that closes Notepad++ from
// NPPN_READY (NWScript-Npp at its first start), ran the whole close inside the call, and the plugins after it got
// NPPN_READY with the editors already destroyed (kit 13).

#pragma once
#include <string>
#include <windows.h>

namespace NppRtCrash
{
	void init();
	std::wstring describeAndDump(const wchar_t* pluginName);

	struct Crashed {};

	struct Busy
	{
		Busy();
		~Busy();
		Busy(const Busy&) = delete;
		Busy& operator=(const Busy&) = delete;
	};
	bool busy();                   // this thread is inside a plugin call or a notification to the plugins
	void closeLater(HWND hwnd);    // post WM_CLOSE to hwnd when the last Busy of this thread ends

	// EXCEPTION_EXECUTE_HANDLER for a structured exception; a C++ exception, a breakpoint and a stack overflow (no safe
	// way back from that) go on as before
	LONG crashFilter(const EXCEPTION_POINTERS* ep);

	// SEH only: no C++ object that needs unwinding may live in this function
	template <typename Fn>
	bool callSeh(Fn& fn)
	{
		__try
		{
			fn();
			return true;
		}
		__except (crashFilter(GetExceptionInformation()))
		{
			return false;
		}
	}

	template <typename Fn>
	void call(Fn fn)
	{
		Busy busy;
		if (!callSeh(fn))
			throw Crashed{};
	}
}
