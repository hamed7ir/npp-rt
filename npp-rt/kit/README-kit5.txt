notepad++ rt - device test kit 5

what is new since kit 4
- 157 arm32 plugins now (kit 4 had 156). new: zen coding (python).
  its scripts were python 2 code from 2011. they are ported to python 3 now, so they run in pythonscript 3.
- dark menus opened by touch get bigger items now, like windows does with its own menus.
- the setup is the same as kit 4's, with the new plugin list.
- plugins admin downloads still fail until the release is published (the plugin zips go up with it).

1. setup (same tests as kit 4)
   - optional: run dumps-on.cmd as administrator first (a crash then leaves a dump in "dumps").
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a dark look, install. if kit 4 is installed, it updates it.
   - start menu > notepad++ rt. plugins > plugins admin: the available tab lists the arm32 plugins.
2. touch (use your finger)
   - press and hold in the text, then let go: the right-click menu opens.
   - press and hold on a tab: the tab menu opens.
   - press and hold on the left part of the status bar (the language): the language menu opens.
   - compare a menu opened by finger with one opened by mouse or touch cover: by finger the items are taller.
   - tap in the text: the caret goes there. swipe up and down: the text scrolls.
   - if a long press does nothing somewhere, tell me where.
3. portable copy with all 157 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. it loads all 157 at start, so the first start is slow on a surface rt.
   - zen coding (it needs pythonscript, both are in the portable copy): open a new file, language > html,
     type ul>li*3 and press ctrl+alt+enter (or plugins > zen coding - python > expand abbreviation).
     you get a list with 3 items. the first start of python is slow.
   - xml tools, pythonscript and pycalc like in kit 4.
   - if it crashes at start, send the dumps folder: the dump says which plugin.
   - if a plugin shows an error at start, a screenshot of it is enough.
4. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.
5. run dumps-off.cmd as administrator if you ran dumps-on.cmd.

send back
- screenshots of errors, the plugins menu, a menu opened by finger, and anything that looks wrong
- the "dumps" folder if anything crashed
- which device and windows you used
