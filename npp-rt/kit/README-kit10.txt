notepad++ rt - device test kit 10

what is new since kit 9
- kit 9 crashed at start in nwscript-npp (your dump showed where). the plugin read its svg icons as if each one
  ended with a zero byte. four of them don't, so the reader ran into the next icon, failed, and the plugin used
  the empty result. now it reads each icon by its size.
- a crashing plugin no longer closes notepad++ rt. before, an access violation in a plugin took the whole program
  down (upstream works the same way). now notepad++ rt shows "plugin crash" with what happened, writes a dump into
  the "dumps" folder inside the portable folder, turns that plugin off until the next start, and keeps going.
  i could only test this part on the x64 build here, so if a plugin crashes, tell me if notepad++ rt stayed open.
- good news from your kit 9 dump: 111 plugins were loaded when it crashed, far past the 60th, where the
  "dll initialization routine failed" errors started before. that fix works.
- 2 plugins are out, 152 now. npp-highlighter: upstream's list says it only works up to notepad++ 8.5, so
  notepad++ skipped it anyway. nppsaveasadmin: upstream's list blocks it after notepad++ 8.6.4, and our build
  slipped past that check.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 9 is installed, it updates it.
2. portable copy with all 152 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. the window must come up.
   - if a "plugin crash" message comes: take a screenshot, press ok and go on. notepad++ rt should stay open.
   - plugins menu: count the plugins in it, or take a screenshot (it is long, a few screenshots are fine).
   - jn: if it says it crashed, take a screenshot of that message.
   - try plugins after m in the list, they never ran before: nwscript-npp, nppexec, nppftp, multireplace,
     nppsnippets, npptags, tagsview, xmltools, pythonscript.
   - with dual scrollbars on, the left scroll bar must be dark.
   - if it hangs: task manager > details > notepad++.exe > create dump file, and send it.
   - close notepad++ rt. if windows says it stopped working: run dumps-on.cmd as administrator, do it once
     more, then run dumps-off.cmd. windows puts that dump into the "dumps" folder next to dumps-on.cmd.
3. go with gonpp (if you want to try your go port)
   - unzip go-1.23.3-winarm32.zip and rename its folder go-1.23.3 to c:\go, so c:\go\bin\go.exe is there.
   - open a .go file in notepad++ rt, then plugins > gonpp > go run. the output window shows what it printed.
     the first run takes a while.
   - tell me if go.exe runs at all, on rt 8.1 and on windows 10.
4. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- screenshots of errors, plugin crash messages, the plugins menu, and anything that looks wrong
- both "dumps" folders, if they have files
- the task manager dump, if it hung
