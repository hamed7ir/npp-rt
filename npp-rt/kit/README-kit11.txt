notepad++ rt - device test kit 11

what is new since kit 10
- the "a dynamic link library (dll) initialization routine failed" errors from python indent on are fixed, and so
  is the crash after the window came up. your kit 10 dump showed that all 128 fiber storage slots were used up
  again. the fix in kit 8 covered only one half of each plugin's c runtime; the other half looks those functions up
  by name at start, so every plugin still took one slot, and after about 118 plugins there were none left. then the
  graphics driver, which windows loads when the window first draws, could not get its slot and crashed. now both
  halves use thread storage, and the slots stay free for windows and the driver.
- on the x64 test build here, all plugins together now ask for those slots 9 times instead of 138 times.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 10 is installed, it updates it.
2. portable copy with all 152 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. no "dll initialization routine failed" errors this time, and the window must stay.
   - if a "plugin crash" message comes: take a screenshot, press ok and go on. notepad++ rt should stay open.
   - plugins menu: count the plugins in it, or take a screenshot (it is long, a few screenshots are fine).
   - jn: if it says it crashed, take a screenshot of that message.
   - try plugins after m in the list, they never ran before: nwscript-npp, pythonscript, python indent, quicktext,
     regexviewer, xmltools, nppexec, nppftp, multireplace, nppsnippets, npptags, tagsview.
   - with dual scrollbars on, the left scroll bar must be dark.
   - if it hangs: task manager > details > notepad++.exe > create dump file, and send it.
   - close notepad++ rt. if windows says it stopped working: run dumps-on.cmd as administrator, do it once
     more, then run dumps-off.cmd. windows puts that dump into the "dumps" folder next to dumps-on.cmd.
3. go with gonpp (if you want to try your go port)
   - unzip go-1.23.3-winarm32.zip and rename its folder go-1.23.3 to c:\go, so c:\go\bin\go.exe is there.
   - open a .go file in notepad++ rt, then plugins > gonpp > go run. the output window shows what it printed.
   - tell me if go.exe runs at all, on rt 8.1 and on windows 10.
4. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- screenshots of errors, plugin crash messages, the plugins menu, and anything that looks wrong
- both "dumps" folders, if they have files
- the task manager dump, if it hung
