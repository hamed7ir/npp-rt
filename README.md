# notepad++ rt

![notepad++ rt 8.9.9.1](npp-rt/branding/poster-8.9.9.1.png)

notepad++ for arm32 windows: surface rt and surface 2 on windows rt 8.1, and surface 2 on windows 10 arm32 (15035).
and for x64 windows, for pcs that want the rt look.
it is an unofficial port of notepad++ by don ho, he doesn't make or support it. upstream ships x86, x64 and arm64 only.

## what is in it
- notepad++ 8.9.9.1, built for arm32 (thumb-2) with llvm-rt 2.4, pgo + thinlto. the profile comes from a real run
  on a surface 2 (npp-rt/pgo). the x64 build is pgo + thinlto too.
- the rt look: dark mode with the rt colours (kodi rt purple first), each with its own editor theme, and the icons
  in the same colour. the classic light look of upstream notepad++ is the other choice.
- rt 8.1 and 15035 have no dark mode api, so notepad++ rt draws the menus, scroll bars, buttons, lists and tooltips
  itself. the title bar stays as windows draws it.
- touch: press and hold opens the right-click menus (text, tabs, status bar). dark menus opened by touch get
  bigger items, like windows' own menus.
- plugins: plugins admin shows 152 arm32 plugins, built from their source (pgo + thinlto for the 97 the training
  ran enough). they download from github.com/hamed7ir/npp-rt-plugins and are checked by their sha256.
  pythonscript is 3.0.27 with python 3.14, and zen coding is ported to python 3 for it.
  see npp-rt/PLUGINS.md for each plugin, also the ones that can't be built for arm32.
- a plugin that crashes doesn't close notepad++: you get a message with what happened and a dump, and that plugin
  is off until the next start.
- setup like 7-zip rt's: per user, no admin, look choice, "edit with notepad++ rt" in the explorer menu,
  "open with" for text files, clean uninstall.
- its own update check: ? > update notepad++ (and once a day) asks github for notepad++ rt releases.
- its own name, window class and settings folder (%appdata%\Notepad++ RT). it never mixes with an official notepad++.

## install
download Npp-RT-Setup-<version>-arm32.exe from the releases page and run it. (github changes the "++" in file
names, so the files say npp.)
rt refuses msi files and the nsis loader is x86, so setup is a .net 4 program that runs everywhere.

no setup: Npp-RT-<version>-arm32-portable.zip, unzip it anywhere. its settings stay in its folder.

x64: Npp-RT-Setup-<version>-x64.exe or Npp-RT-<version>-x64-portable.zip. on x64, plugins admin shows upstream's
own x64 plugin list, so every x64 plugin is there.

## this repository
- the branch npp-rt: upstream's 8.9.9.1 release, then one commit per change of notepad++ rt, then the npp-rt
  folder. upstream's readme is README-NOTEPAD++.md.
- npp-rt/: the build scripts, the plugin recipes and patches, the installer, the themes, the shell extension, the
  pgo trainer and the release's profiles, the device test kits. how to build it: npp-rt/RECIPE.md.

## licence
gpl-3.0, like notepad++. each plugin keeps its own licence. where each plugin's source comes from (its repository
and commit, or its sourceforge files) is in npp-rt/plugins/SOURCES.md; our patches for them are in
npp-rt/plugins/patches.
