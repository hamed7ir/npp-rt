notepad++ rt - device test kit 15

kit 15 = kit 14 + icons in the colour of your look. if you didn't test kit 14 yet, test this one instead.

what is new since kit 14
- the look you pick in setup picks the icons too: the program icon (start menu, desktop, taskbar, the window), the
  uninstall entry, and the "edit with notepad++ rt" menu. classic keeps the original green icon.
- the file types notepad++ rt opens get their own icon in notepad++ style: a page in your colour with its type on it
  (txt, xml, json, py, c++, html ...) and the chameleon. explorer shows it for a type once you make notepad++ rt its
  default app (open with > choose another app > always).
- pick another rt colour later in settings > preferences > dark mode: the window icon changes at once, and the
  shortcuts, the taskbar pin and the file type icons follow. that's only in the installed copy; the portable copy
  changes its window icon.
- explorer keeps old icons for a while. if one stays old, sign out and in again.

what kit 14 fixed (in this kit too)
- the crash at the first start (nwscript-npp restarted notepad++ while the plugins were still starting).
- plugins menu: one list with plugins admin at the top, and the mouse wheel scrolls it.
- the light strip right of the editor, plugins admin's header and check boxes, the snippets panel, the panel borders:
  all dark.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe. pick a look: the icon next to it shows the colour. install.
   - look at the start menu shortcut and the taskbar icon of notepad++ rt.
   - right click a file: "edit with notepad++ rt" has the icon in your colour.
   - make notepad++ rt the default app for .txt: the .txt files get the txt icon in your colour.
   - settings > preferences > dark mode: pick another rt colour. the window icon changes; the shortcut, the taskbar
     pin and the .txt icon follow.
2. portable copy with all 152 plugins (folder "Notepad++ RT portable with all plugins")
   - unzip it to a new folder, so it really is a first start, and start notepad++.exe there.
   - answer the messages at the first start. it must not crash, and it should not close and start again by itself.
   - plugins menu: plugins admin at the top, one list, the mouse wheel scrolls it.
   - the strip right of the editor must be dark. plugins admin: header and check boxes dark. snippets panel dark.
   - remember: nppvim's vim keys are on (plugins > nppvim > toggle vim mode switches them off).
   - if a "plugin crash" message comes: take a screenshot, press ok and go on. notepad++ rt should stay open.
   - if it hangs: task manager > details > notepad++.exe > create dump file, and send it.
   - close notepad++ rt. if windows says it stopped working: run dumps-on.cmd as administrator, do it once
     more, then run dumps-off.cmd. windows puts that dump into the "dumps" folder next to dumps-on.cmd.
3. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- screenshots of errors, plugin crash messages, the icons (setup, start menu, taskbar, a .txt file, the right click
  menu), and anything that looks wrong
- both "dumps" folders, if they have files (the one next to notepad++.exe too)
- the task manager dump, if it hung
- how fast the start feels, for the pgo build next
