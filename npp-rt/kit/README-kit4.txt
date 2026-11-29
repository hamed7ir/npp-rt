notepad++ rt - device test kit 4

what is new since kit 3
- 156 arm32 plugins now (kit 3 had 153). new: xml tools, pythonscript, pycalc.
- pythonscript is 3.0.27 with python 3.14 (the python of kodi rt). upstream's pythonscript 2.1 needs python 2.7,
  and there is no python 2.7 for arm32. scripts written for python 2 need changes.
- pycalc has its own copy of python, so it can run next to pythonscript.
- zen coding (python) is not in the list: its scripts are python 2 code from 2011.
- the setup is the same as kit 3's, with the new plugin list.
- plugins admin downloads still fail until the release is published (the plugin zips go up with it).

1. setup (same tests as kit 3)
   - optional: run dumps-on.cmd as administrator first (a crash then leaves a dump in "dumps").
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 3 is installed, it updates it.
   - start menu > notepad++ rt. plugins > plugins admin: the available tab lists the arm32 plugins.
2. portable copy with all 156 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. it loads all 156 at start, so the first start is slow on a surface rt.
   - xml tools: open an xml file. plugins > xml tools > pretty print, then check xml syntax now.
   - pythonscript: plugins > python script > show console. type these, one at a time:
       import sys; print(sys.version)
       editor.addText("hello from python")
     then plugins > python script > scripts > samples: run one.
     the first start of python is slow (it compiles its library once).
   - pycalc: plugins > pycalc > enabled. type 2**100 on a line and press enter: the result comes below.
   - with pycalc on, use the pythonscript console again. both must keep working.
   - try the other plugins you use, like with kit 3.
   - if it crashes at start, send the dumps folder: the dump says which plugin.
   - if a plugin shows an error at start, a screenshot of it is enough.
3. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.
4. run dumps-off.cmd as administrator if you ran dumps-on.cmd.

send back
- screenshots of errors, the plugins menu, and anything that looks wrong
- the "dumps" folder if anything crashed
- which device and windows you used
