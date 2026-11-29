notepad++ rt - device test kit 2

what is new since kit 1
- the rt look: dark mode with the rt colours (kodi rt purple first), and the classic light look as the other choice.
  menus, scroll bars, buttons and tooltips are drawn dark by notepad++ rt itself, because rt 8.1 and 15035 have
  no dark mode api. the title bar stays as windows draws it.
- setup like 7-zip rt's: per user, no admin, look choice, "edit with notepad++ rt" in the explorer menu,
  "open with" for text files, uninstall.
- its own update check (? > update notepad++) asks github for notepad++ rt releases. nothing is published yet,
  so it says it could not check. that is expected.
- plugins admin uses our arm32 plugin list. the plugin downloads are not published yet either, so installing
  from plugins admin fails for now. the plugins are in the portable copy instead (below).

1. setup
   - optional: run dumps-on.cmd as administrator first (a crash then leaves a dump in "dumps").
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install.
   - start menu > notepad++ rt. check the look, then settings > preferences > dark mode > "rt colour:" and try
     another colour, and "light mode" for the classic look.
   - right click a .txt file in explorer: "edit with notepad++ rt". select 3 files, use it once: all 3 open.
   - right click a .txt file > open with: notepad++ rt is in the list.
2. portable copy with all the arm32 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. the plugins menu should list about 55 plugins. try a few you know.
   - if it crashes at start, send the dumps folder: the dump says which plugin.
   - on rt 8.1, "language selector" and "npp ai assistant" cannot load (they need a windows 10 function).
     notepad++ rt says so at start. on 15035 they should load.
3. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.
   it removes the program, the menu entries and "open with". your settings in %appdata%\Notepad++ RT stay.
4. run dumps-off.cmd as administrator if you ran dumps-on.cmd.

send back
- screenshots: main window, a right-click menu, settings > preferences > dark mode, plugins menu
- the "dumps" folder if anything crashed
- which device and windows you used
