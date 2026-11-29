// This file is part of Notepad++ RT, a port of Notepad++ to ARM32 Windows (Windows RT 8.1, Windows 10 ARM32).
// GPL-3.0-or-later, like Notepad++.
//
// The update check (instead of upstream's updater, which would install the official x86/x64/ARM64 Notepad++).
// Asks GitHub's public releases API for the latest Notepad++ RT release (its tag is the Notepad++ version it is
// built from, like 8.9.9.1; a fix of ours = 8.9.9.1.1) and compares it with this build. A newer release shows its
// notes; "Update now" downloads the Setup for this CPU (the release file whose name ends -RT-Setup-<tag>-arm32.exe /
// -x64.exe: GitHub renames the "++" of a file name, so the start of the name does not count), checks its
// size and the SHA-256 GitHub lists for it, and starts it with --update (a copy installed with Setup; a portable
// copy gets the release page). Automatic check: once a day, 20 s after start, when Preferences > MISC.
// "Enable Notepad++ auto-updater" is on; ? > Update Notepad++ checks at once. The request carries no user data:
// a plain GET with the user agent "Notepad++-RT/<version>".
// Test switches (environment variables): NPPRT_UPDATE_URL = another releases/latest URL (http allowed),
// NPPRT_UPDATE_TAG = compare as if this build were that version; with either, the automatic check runs 2 s after start.

#pragma once
#include <windows.h>

namespace NppRtUpdate
{
	// the main window shows: starts the automatic check (if enabled and not done in the last 20 hours)
	void onStartup(HWND mainWindow, bool autoCheckEnabled);
	// ? > Update Notepad++
	void checkNow(HWND mainWindow);
	// NPPM_INTERNAL_RTUPDATE (posted by the check's thread): shows the result
	void onResult(HWND mainWindow, WPARAM wParam, LPARAM lParam);
	// the main window's WM_TIMER for kTimerId
	constexpr UINT_PTR kTimerId = 0x4E525455;   // "NRTU"
	void onTimer(HWND mainWindow);
}
