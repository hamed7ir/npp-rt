notepad++ rt - device test kit 12

what is new since kit 11
- the hang: your dump showed nppvim, the vim keys plugin, moving the cursor up one line 403 million times. vim keys
  are on from the start when nppvim is installed. in its normal mode, digits you type are a repeat count for the
  next key. a long number made that count overflow into a huge one, so the next key repeated almost forever. now a
  count has at most 4 digits. to type normally with nppvim installed: plugins > nppvim > toggle vim mode.
- nwscript-npp: its missing files (autoCompletion\nwscript.xml, functionList\nwscript.xml) are in the kit now.
- dark scroll bars in panels on rt: tree views and lists in panels now get dark scroll bars too, like the
  horizontal one under tags you circled, and the ones of notepad++'s own panels (function list ...).
- the white box under "templates" in the snippets panel and the white square at the bottom right of the editor are
  the same on the official notepad++: those plugins don't follow dark mode there. i left them.
- the white strip right of the editor with the small blue mark is scrollmarks' marker bar. on the x64 build here it
  is dark, so i don't know yet why it is white on your tablet. a close screenshot of it would help.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 11 is installed, it updates it.
2. portable copy with all 152 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. no nwscript message, and it should not hang now.
   - remember: nppvim's vim keys are on. switch them off (plugins > nppvim > toggle vim mode) to type normally.
   - if a "plugin crash" message comes: take a screenshot, press ok and go on. notepad++ rt should stay open.
   - plugins menu: count the plugins in it, or take a screenshot (it is long, a few screenshots are fine).
   - try plugins after m in the list: nwscript-npp, pythonscript, python indent, quicktext, regexviewer, xmltools,
     nppexec, nppftp, multireplace, nppsnippets, npptags, tagsview.
   - with dual scrollbars on, the left scroll bar must be dark, and the scroll bars in the tags panel too.
   - if it hangs: task manager > details > notepad++.exe > create dump file, and send it.
   - close notepad++ rt. if windows says it stopped working: run dumps-on.cmd as administrator, do it once
     more, then run dumps-off.cmd. windows puts that dump into the "dumps" folder next to dumps-on.cmd.
3. go with gonpp (if you want to try your go port)
   - unzip go-1.23.3-winarm32.zip and rename its folder go-1.23.3 to c:\go, so c:\go\bin\go.exe is there.
   - open a .go file in notepad++ rt, then plugins > gonpp > go run. the output window shows what it printed.
4. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- screenshots of errors, plugin crash messages, the plugins menu, and anything that looks wrong
- both "dumps" folders, if they have files
- the task manager dump, if it hung
