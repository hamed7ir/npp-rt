notepad++ rt - device test kit 6

what is new since kit 5
- why most plugins did not run: upstream ships many plugins with files next to the dll (settings, dictionaries,
  scripts, help), and our build copied only the dll. now 69 plugins get their files, from each plugin's own source.
  some: jn (its scripts), linter++, multireplace, htmltag, quicktext, nppsnippets, fwdataviz, nesteddsv,
  gotolinecol, nppopenai (its certificates).
- nppsaveasadmin and activex get their helper programs, built for arm32.
- imagepreview made notepad++ hang when it closes, and locationnavigate crashed it. both fixed.
- not in the list any more: notepadstarter (it changes windows' notepad), treesitter (no arm32 grammars),
  mzc8051 (closed compiler), npptags and tagsview (they need ctags, not built for arm32 yet).
- 152 plugins in the list now.
- the setup is the same as kit 5's, with the new plugin list.

1. setup (same tests as kit 5)
   - optional: run dumps-on.cmd as administrator first (a crash then leaves a dump in "dumps").
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 5 is installed, it updates it.
2. portable copy with all 152 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. some plugins ask once at the first start: activex (register? say no),
     dark mode c (your location), bigfiles (first time note). gonpp says it needs go.exe at every start. all normal.
   - try the plugins that did not run in kit 5, like jn, linter++, multireplace, htmltag, quicktext, nppsnippets.
   - close notepad++ rt. it must close without a message. if windows says notepad++ rt stopped working, tell me:
     htmltag is the suspect (on x64 it breaks memory when notepad++ unloads it).
   - if a plugin shows an error, a screenshot of it is enough.
3. touch (same as kit 5): press and hold in the text, on a tab and on the status bar opens their menus.
4. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.
5. run dumps-off.cmd as administrator if you ran dumps-on.cmd.

send back
- screenshots of errors and anything that looks wrong
- which plugins still do not work, and what they do
- the "dumps" folder if anything crashed
