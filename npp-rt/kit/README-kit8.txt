notepad++ rt - device test kit 8

what is new since kit 7
- the "a dynamic link library (dll) initialization routine failed" errors are fixed. each plugin carries its own
  copy of the c runtime, and each copy takes 2 of the 128 fiber storage slots that rt 8.1 and windows 10 15035
  give a process. after about 60 plugins they ran out, so every plugin after that failed to start. now the
  runtimes use thread storage instead (1088 slots). newer windows have 4080 fiber slots, so my tests never saw it.
- the scroll bar of dual scrollbars (and of any plugin with its own scroll bar control) is dark now on rt.
- when a plugin crashes into notepad++, the message says what it was, and notepad++ rt writes a dump into the
  "dumps" folder next to its settings (in the portable copy: the "dumps" folder next to notepad++.exe).
- jn: still being looked at. its crash message now says what it throws.
- 154 plugins in the list, like kit 7.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 7 is installed, it updates it.
2. portable copy with all 154 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. the dll initialization errors must be gone.
   - plugins menu: count the plugins in it, or take a screenshot (it is long, a few screenshots are fine).
   - jn will still say it crashed: please take a screenshot of that message. its dump lands in the "dumps"
     folder inside the portable folder.
   - try plugins after m in the list, they never ran before: nppexec, nppftp, multireplace, nppsnippets,
     npptags, tagsview, xmltools, pythonscript.
   - with dual scrollbars on, the left scroll bar must be dark.
   - close notepad++ rt. if windows says it stopped working: run dumps-on.cmd as administrator, do it once
     more, then run dumps-off.cmd. windows puts that dump into the "dumps" folder next to dumps-on.cmd.
3. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- screenshots of errors, the plugins menu, and anything that looks wrong
- both "dumps" folders, if they have files
