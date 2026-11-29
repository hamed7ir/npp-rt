notepad++ rt - device test kit 3

what is new since kit 2
- 153 arm32 plugins now (kit 2 had 55): every plugin with open c/c++/rust source that can work on arm32.
  see PLUGINS.md in the repo for the full list and why the others can't (c#/.net, delphi, webview2, mfc ...).
- plugins that called windows 10 dpi functions now load on rt 8.1 too.
- the setup is the same as kit 2's, with the new plugin list.
- plugins admin downloads still fail until the release is published (the plugin zips go up with it).

1. setup (same tests as kit 2)
   - optional: run dumps-on.cmd as administrator first (a crash then leaves a dump in "dumps").
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 2 is installed, it updates it.
   - start menu > notepad++ rt. plugins > plugins admin: the available tab lists the arm32 plugins.
2. portable copy with all 153 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. it loads all 153 at start, so the first start is slow on a surface rt.
   - try the plugins you use. good ones to try: compare (compareplus), dspellcheck, nppftp, nppexec,
     multireplace, json viewer, hex editor, xml tree, explorer, luascript, markdown table editor.
   - if it crashes at start, send the dumps folder: the dump says which plugin.
   - if a plugin shows an error at start, a screenshot of it is enough.
3. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.
4. run dumps-off.cmd as administrator if you ran dumps-on.cmd.

send back
- screenshots of errors, the plugins menu, and anything that looks wrong
- the "dumps" folder if anything crashed
- which device and windows you used
