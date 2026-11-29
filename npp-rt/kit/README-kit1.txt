notepad++ rt - device test kit 1 (first arm32 build)

what this is
the first arm32 build of notepad++ 8.9.9.1 for surface rt / surface 2.
no theme work yet, no setup yet. it is portable: settings stay in its own folder.
plugins inside: mimetools, nppconverter, nppexport (the three upstream ships).

how to test
1. optional, so a crash leaves a dump: run dumps-on.cmd as administrator.
2. open "Notepad++ RT\notepad++.exe".
3. check:
   - it starts, the title says "Notepad++ RT"
   - open a few files (.txt, .xml, .cpp ...): colours, scrolling, typing, find/replace (ctrl+f, ctrl+h)
   - plugins menu: mime tools, converter, nppexport are there and work (plugins > mime tools > base64 encode ...)
   - ? > about notepad++: says "(ARM 32-bit)"
   - settings > preferences > dark mode: switch dark on, look at menus, scroll bars, dialogs (expected: some parts
     stay light on rt 8.1 / 15035; that is the next job)
4. close it. run dumps-off.cmd as administrator if you ran dumps-on.cmd.

send back
- a few screenshots (normal + dark mode)
- the "dumps" folder if something crashed
- which device and windows (surface rt 8.1 / surface 2 8.1 / surface 2 15035)
