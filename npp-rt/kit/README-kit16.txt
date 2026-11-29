notepad++ rt - device test kit 16

kit 16 = kit 15 + the three things from your kit 15 test.

what is new since kit 15
- the white strip right of the editor with c++: it was inside the editor. scrollmarks (the bar with marks next to
  the scroll bar, it shows with c++) takes room there and at 150 % paints only part of it; windows filled the rest
  white. that rest is painted dark now.
- scroll bars turned white while you dragged them: windows draws them in the old style while you hold the mouse on
  them. notepad++ rt paints them dark again while you drag. i couldn't try this one here (it needs a real mouse), so
  tell me if any scroll bar still turns white.
- plugins menu: the up and down arrows at its ends are in the accent colour now. an arrow is dim when the menu can't
  scroll further that way. the mouse wheel still scrolls it.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe and install over kit 15.
   - open a c++ file: no white strip right of the editor.
   - drag the scroll bars (the editor's, the snippets list's, the tags panel's): they must stay dark.
   - plugins menu: the arrows at the top and the bottom must be easy to see.
   - the icons from kit 15 are still there: start menu, taskbar, a .txt file, the right click menu.
2. portable copy with all 152 plugins (folder "Notepad++ RT portable with all plugins")
   - unzip it to a new folder and start notepad++.exe there. the same checks as above.
   - remember: nppvim's vim keys are on (plugins > nppvim > toggle vim mode switches them off).
   - if a "plugin crash" message comes: take a screenshot, press ok and go on. notepad++ rt should stay open.
   - if it hangs: task manager > details > notepad++.exe > create dump file, and send it.
   - close notepad++ rt. if windows says it stopped working: run dumps-on.cmd as administrator, do it once
     more, then run dumps-off.cmd. windows puts that dump into the "dumps" folder next to dumps-on.cmd.
3. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- screenshots of anything white or light that should be dark, and anything else that looks wrong
- both "dumps" folders, if they have files (the one next to notepad++.exe too)
- the task manager dump, if it hung
- how fast the start feels, for the pgo build next
