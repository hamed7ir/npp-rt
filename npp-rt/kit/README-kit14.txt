notepad++ rt - device test kit 14

what is new since kit 13
- the crash at the first start: nwscript-npp. at its first start it copies its files and then closes notepad++ to
  restart it. that close came while notepad++ was still telling the plugins it was ready, so pipehat, pythonscript
  and virtualfolders got there after notepad++ had closed its editors. now notepad++ waits with any close until the
  plugins are done (also when you press close while a plugin's message is open at start). and nwscript-npp doesn't
  restart notepad++ at its first start any more, so the first start isn't twice as long.
- plugins menu: one list again, with plugins admin and open plugins folder at the top. the columns didn't fit the
  screen with this many plugins. the mouse wheel scrolls the menu now.
- the light strip right of the editor: it was notepad++'s own window background showing through a gap between the
  editor and the snippets panel. that background is dark now.
- plugins admin: the list header and the check boxes are dark.
- snippets panel: the library box and the filter field are dark.
- the borders around lists and trees in panels (tags, snippets) are dark.
- the small light square at the bottom right of the editor is still there. normal notepad++ shows it too.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 13 is installed, it updates it.
2. portable copy with all 152 plugins (folder "Notepad++ RT portable with all plugins")
   - unzip it to a new folder, so it really is a first start, and start notepad++.exe there.
   - answer the messages that come at the first start. it must not crash, and notepad++ rt should not close and
     start again by itself.
   - plugins menu: plugins admin at the top, one list. scroll it with the mouse wheel.
   - the strip right of the editor must be dark.
   - plugins admin: header and check boxes dark.
   - remember: nppvim's vim keys are on (plugins > nppvim > toggle vim mode switches them off).
   - if a "plugin crash" message comes: take a screenshot, press ok and go on. notepad++ rt should stay open.
   - if it hangs: task manager > details > notepad++.exe > create dump file, and send it.
   - close notepad++ rt. if windows says it stopped working: run dumps-on.cmd as administrator, do it once
     more, then run dumps-off.cmd. windows puts that dump into the "dumps" folder next to dumps-on.cmd.
3. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- screenshots of errors, plugin crash messages, the plugins menu, and anything that looks wrong
- both "dumps" folders, if they have files (the one next to notepad++.exe too)
- the task manager dump, if it hung
