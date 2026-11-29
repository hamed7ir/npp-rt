// This file is part of Notepad++ RT, a port of Notepad++ to ARM32 Windows (Windows RT 8.1, Windows 10 ARM32).
// GPL-3.0-or-later, like Notepad++.
//
// When a plugin's exception reaches Notepad++ ("Plugin Crash", "Plugin Exception"), nothing showed what it was.
// init() starts keeping a copy of the last exception of each thread; describeAndDump() names that exception for the
// message (code, the C++ type from its throw information, a thrown string) and writes a minidump of that moment into
// <settings folder>\dumps.

#pragma once
#include <string>

namespace NppRtCrash
{
	void init();
	std::wstring describeAndDump(const wchar_t* pluginName);
}
