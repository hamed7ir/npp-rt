// This file is part of Notepad++ RT, a port of Notepad++ to ARM32 Windows (Windows RT 8.1, Windows 10 ARM32).
// GPL-3.0-or-later, like Notepad++.
//
// The program and file type icons in the look's colour. NppRT-icons.dll, next to notepad++.exe (npp-rt\branding\
// make-icon-sets.py), has them for every RT colour and for Classic (the original icon): colour c (an RT tone minus 8,
// Classic = 8) has the program icon at resource id (c + 1) * 100 + 99 and file type icon n at (c + 1) * 100 + n.
// apply() gives the window the program icon of the current look (an RT tone with dark mode on, else Classic). In the
// copy Setup installed (HKCU\Software\Notepad++ RT\Path is this folder) it also writes IconColour (NppShellRT.dll's
// menu icon reads it) and, when the colour changed, points the shortcuts Setup made, taskbar pins of notepad++.exe,
// the "Open with" types Notepad++RT.<ext>, the app's icon in Default Programs and the uninstall entry at the icons in
// that colour, as Setup does (Setup.cs Colours). A portable copy only changes its window icon.

#pragma once
#include <windows.h>

namespace NppRtIcons
{
	// the colour of the look: 0-7 an RT colour, 8 Classic
	int colour();

	// at start and whenever dark mode or its colour changes
	void apply(HWND mainWindow);
}
