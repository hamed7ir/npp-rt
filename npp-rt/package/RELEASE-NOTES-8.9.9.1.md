# notepad++ rt 8.9.9.1

notepad++ 8.9.9.1 for windows rt 8.1 (surface rt, surface 2) and windows 10 arm32 (surface 2), and for x64 windows. it's an unofficial port of don ho's notepad++, he doesn't make or support it.

## what's different from the official notepad++
- native arm32 (thumb-2) build with llvm-rt 2.4, pgo + thinlto. the profile comes from a real run on a surface 2: an automatic training that goes through every language, find and replace, macros, the looks and the plugins. the x64 build is pgo + thinlto too.
- the rt look: dark mode with the rt colours (kodi rt purple first, then blue, teal, green, orange, red, pink and gray), each with its own editor theme. the classic light look of notepad++ is the other choice. setup asks which one, preferences > dark mode changes it later.
- rt 8.1 and windows 10 15035 have no dark mode api, so notepad++ rt draws the menus, scroll bars, buttons, lists and tooltips itself. the icons follow the colour too.
- touch: press and hold opens the right-click menus. menus opened by touch get bigger items.
- plugins admin with 152 arm32 plugins, built from their source. plugins admin downloads them from github.com/hamed7ir/npp-rt-plugins and checks them by their sha256. pythonscript is 3.0.27 with python 3.14. the ones that can't be built for arm32 are in npp-rt/PLUGINS.md (in the source) with the reason.
- a plugin that crashes doesn't close notepad++ any more: you get a message with what happened and a dump, and that plugin is off until the next start.
- its own name, window class and settings folder (%appdata%\Notepad++ RT), so it never mixes with an official notepad++.
- update check: once a day it asks github if there's a newer notepad++ rt and shows what's new. "update now" downloads the setup, checks it against the sha256 github lists, and runs it. ? > update notepad++ checks right away. nothing about you is sent.

## which file
- **arm32** (`Npp-RT-Setup-8.9.9.1-arm32.exe`): surface rt and surface 2 on windows rt 8.1, surface 2 on windows 10 arm32. the same file for both.
- **x64** (`Npp-RT-Setup-8.9.9.1-x64.exe`): 64-bit windows, for pcs that want the rt look. its plugins admin shows upstream's own x64 plugin list.
- setup is per user, no admin. pick your look in it. "edit with notepad++ rt" in the explorer menu, "open with" for text files, start menu, clean uninstall. running a newer setup updates in place and keeps your settings.
- **portable** (`Npp-RT-8.9.9.1-arm32-portable.zip`, `Npp-RT-8.9.9.1-x64-portable.zip`): unzip it anywhere and run notepad++.exe. the settings stay in its folder. it comes with the same three plugins as setup, plugins admin has the rest.

## known issues
- nppvim starts with vim mode on (its own default): letters are vim commands until you press i. plugins > nppvim > toggle vim mode turns it off.
- with many plugins on, starting gets slower on the tablets. with all 152 at once it crashed once while closing in our tests. if it happens to you, tell us which plugins you have.

sha256 of the four files is in `SHA256SUMS.txt`. the files are not signed, so smartscreen may warn: "more info" -> "run anyway". source and build recipe: https://github.com/hamed7ir/npp-rt (where each plugin's source comes from is in npp-rt/plugins/SOURCES.md, our patches for them are in npp-rt/plugins/patches). license: gpl-3.0, like notepad++. each plugin keeps its own license.
