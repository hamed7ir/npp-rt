notepad++ rt - device test kit 13

what is new since kit 12
- the crash: your dump showed jn. jn takes over every menu click in notepad++, and it took data on notepad++'s own
  menu items for one of its own menu items. on rt that data belongs to notepad++ rt's dark menus, so the first
  menu click crashed. now jn only uses its own items.
- nppopenai: no message at every start any more. it says the api key is missing when you ask openai.
- plugins menu: plugins admin and open plugins folder are at the top now. with all plugins it opens in columns
  that fit the screen, so every plugin is in reach. old windows menus don't scroll with the wheel, so i made it
  wide instead of long.
- the light strip right of the editor was the splitter between the editor and the snippets panel. it paints
  itself dark every time now.
- dspellcheck could crash when you closed notepad++ soon after it started. fixed.
- plugins admin was dark here. if yours was light: was it the installed copy with the classic look? tell me.
- slow start: each of the 152 plugins starts with notepad++, so the portable copy with all plugins is the slowest
  case. the setup's copy has 3 plugins and starts much faster. notepad++ rt is already built with thinlto. pgo can
  help more, but it needs a test run on your tablet: i make a special notepad++.exe, you use it for a while, send
  me the files it writes, and i build a faster one from them. say if you want that.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 12 is installed, it updates it.
2. portable copy with all 152 plugins (folder "Notepad++ RT portable with all plugins")
   - start notepad++.exe there. no nppopenai message.
   - use the menus. it must not crash.
   - plugins menu: plugins admin at the top, all plugins in columns.
   - the strip right of the editor must be dark.
   - remember: nppvim's vim keys are on (plugins > nppvim > toggle vim mode switches them off).
   - if a "plugin crash" message comes: take a screenshot, press ok and go on. notepad++ rt should stay open.
   - if it hangs: task manager > details > notepad++.exe > create dump file, and send it.
   - close notepad++ rt. if windows says it stopped working: run dumps-on.cmd as administrator, do it once
     more, then run dumps-off.cmd. windows puts that dump into the "dumps" folder next to dumps-on.cmd.
3. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- screenshots of errors, plugin crash messages, the plugins menu, and anything that looks wrong
- both "dumps" folders, if they have files
- the task manager dump, if it hung
