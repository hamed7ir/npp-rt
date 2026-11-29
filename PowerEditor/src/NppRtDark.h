// This file is part of Notepad++ RT, a port of Notepad++ to ARM32 Windows (Windows RT 8.1, Windows 10 ARM32).
// GPL-3.0-or-later, like Notepad++.
//
// Dark mode on Windows that has no dark mode API (before Windows 10 1809: Windows RT 8.1, Windows 10 build
// 15035, Windows 7/8): Notepad++ already draws most of its controls itself, but popup menus, scroll bars and
// tooltips come from Windows and stay light. These are painted here, the way 7-Zip RT does it:
//   - popup menus: owner-drawn while they are open (a thread hook converts the items after the owner's
//     WM_INITMENUPOPUP, the owner window gets a subclass for WM_MEASUREITEM / WM_DRAWITEM / WM_MENUCHAR, the items
//     are put back on WM_UNINITMENUPOPUP), the menu window's border is painted over;
//   - scroll bars: the classic ones (no hover animation) painted over after Windows has drawn them;
//   - tooltips: classic look with the dark colours.
// The mouse wheel scrolls a menu taller than the screen (Windows scrolls those only through the arrows at their ends),
// in light mode too.
// Nothing here runs where Windows has the dark mode API (NppDarkMode::isExperimentalSupported()).
// Test switch: environment variable NPPRT_OLD_DARKMODE=1 makes any Windows behave like RT 8.1 here.

#pragma once
#include <windows.h>

namespace NppRtDark
{
	// true when this code paints (dark mode on, no Windows dark mode API)
	bool isActive();

	// once, on the UI thread, after NppDarkMode::initDarkMode()
	void init();

	// called where Notepad++ gives a control the "DarkMode_Explorer" theme (scroll bars, tree views, tooltips):
	// takes over the scroll bars / tooltip colours while isActive(), gives the control back otherwise
	void themeControl(HWND hwnd);

	// every child window with scroll bars (plugin panels)
	void themeChildren(HWND parent);

	// push buttons (and push-like check boxes / radio buttons): drawn dark through NM_CUSTOMDRAW at their parent
	void themeButton(HWND hwnd);
}
