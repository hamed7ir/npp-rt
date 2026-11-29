notepad++ rt - device test kit 17

kit 17 = the pgo build. notepad++.exe and the plugins are built with pgo + thinlto now, from the profiles your
tablet made with pgo kit 1. this is the build for the release, if it works.

what is new since kit 16
- pgo: the training ran 54% of notepad++'s functions. 97 plugins ran enough of their code in the training to get
  pgo too; the other 54 are thinlto only (pgo would have made the parts the training did not reach slower).
- the purple icon for notepad++.exe itself (the portable folder, explorer, alt+tab) and for setup.
- collectioninterface: its about window crashed notepad++ on the tablet in the training (0xc0000409). fixed: the
  plugin destroyed its own dialogs the wrong way, the about window even while it was still opening.
- the rt2.4 strlen fix is in everything now: notepad++, all plugins, the updater, the context menu.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe and install over kit 16.
   - does it feel faster than kit 16? start, open a big file, scroll, search, typing, switching tabs and languages.
   - the icons: start menu, taskbar, a .txt file, the right click menu, alt+tab.
2. portable copy with all plugins (folder "Notepad++ RT portable with all plugins")
   - unzip it to a new folder and start notepad++.exe there.
   - plugins > collectioninterface > about: it must open and close.
   - close notepad++ with all plugins loaded. in the training it crashed once while closing (heap corruption, with
     all 152 plugins). if windows says notepad++ stopped working when you close it: run dumps-on.cmd as
     administrator, do it once more, then run dumps-off.cmd, and send the "dumps" folder.
   - if a "plugin crash" message comes: take a screenshot, press ok and go on.
   - if it hangs: task manager > details > notepad++.exe > create dump file, and send it.
3. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- how fast it feels compared with kit 16 (start, big files, scrolling, typing)
- screenshots of anything that looks wrong
- the dumps, if anything crashed or hung
