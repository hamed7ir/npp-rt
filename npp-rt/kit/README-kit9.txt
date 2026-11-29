notepad++ rt - device test kit 9

what is new since kit 8
- kit 8 hung at start, before its window came up (your dump showed why). gonpp showed its "couldn't find go.exe"
  message while windows was still loading the plugin. on a tablet the touch keyboard reacts to that message box,
  and the two waited for each other forever. now gonpp says nothing at start. it looks for go.exe only when you
  run a go command, and only then says if it is missing.
- gonpp finds go.exe on the path and in c:\go now (goroot and gobin work like before).
- go fmt, go test and go install now work on the folder of the file, so go modules work too, not only old gopath
  "src" folders.
- i checked the other plugins for the same mistake. gonpp was the only one.
- kit 8 stopped at gonpp, the 36th plugin, and the dll initialization errors came after the 60th. so the fix for
  them is still not tested on a device. kit 9 is the first real test.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 8 is installed, it updates it.
2. portable copy with all 154 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. the window must come up, and gonpp must not say anything.
   - no "a dynamic link library (dll) initialization routine failed" errors.
   - plugins menu: count the plugins in it, or take a screenshot (it is long, a few screenshots are fine).
   - jn: if it says it crashed, take a screenshot of that message. its dump lands in the "dumps" folder inside the
     portable folder.
   - try plugins after m in the list, they never ran before: nppexec, nppftp, multireplace, nppsnippets,
     npptags, tagsview, xmltools, pythonscript.
   - with dual scrollbars on, the left scroll bar must be dark.
   - if it hangs again: task manager > details > notepad++.exe > create dump file, like last time, and send it.
   - close notepad++ rt. if windows says it stopped working: run dumps-on.cmd as administrator, do it once
     more, then run dumps-off.cmd. windows puts that dump into the "dumps" folder next to dumps-on.cmd.
3. go with gonpp (if you want to try your go port)
   - unzip go-1.23.3-winarm32.zip and rename its folder go-1.23.3 to c:\go, so c:\go\bin\go.exe is there.
   - open a .go file in notepad++ rt, then plugins > gonpp > go run. the output window shows what it printed.
     the first run takes a while.
   - tell me if go.exe runs at all, on rt 8.1 and on windows 10.
4. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- screenshots of errors, the plugins menu, and anything that looks wrong
- both "dumps" folders, if they have files
- the task manager dump, if it hung
