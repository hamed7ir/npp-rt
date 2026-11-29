# Notepad++ RT build recipe

Everything builds from upstream's own source lists (the .vcxproj files) with small Python drivers; no MSBuild.
Nothing is written into the source tree except the patches of the series.

## What you need
| what | where it was on the build server | override |
|---|---|---|
| llvm-rt 2.4 (clang-cl, lld-link, llvm-readobj) | `F:\cr\rt24-cr` | `RT_TOOLCHAIN` |
| MSVC 14.44 (the last one with ARM32 libraries; ARM32 ATL) | `D:\Program Files\vs22buildtools\VC\Tools\MSVC\14.44.35207` | `RT_VCTOOLS` |
| MFC for ARM 14.44 (XML Tools only): the "MFC for ARM" packages of the VS 2022 17.14 channel, fetched and SHA-256 checked by `plugins\get-mfc-arm.py <VisualStudio.vsman> <dest>` | `F:\npp-rt\deps\atlmfc-14.44-arm\atlmfc` | `RT_MFC` |
| Windows SDK: 10.0.26100 headers + 10.0.19041 ARM32 libraries | `D:\Windows Kits\10` | `RT_WINSDK` |
| CMake 3.31 + Ninja 1.12 (VS 2022 Build Tools) for CMake plugins | `...\Common7\IDE\CommonExtensions\Microsoft\CMake` | |
| Python 3, Roslyn csc + .NET Framework 4.x for Setup | | `NPPRT_CSC` |
| WinGUp v5.4.3 source (gup.exe, Plugins Admin's installer) + `npp-rt\wingup\wingup-rt.patch` | `F:\npp-rt\upstream\wingup` | |
| upstream nppPluginList (texts of the plugin list) | `F:\npp-rt\upstream\nppPluginList` | |

ARM32 target: `--target=thumbv7a-pc-windows-msvc`, static CRT (`/MT`), PE subsystem 6.02 (Windows RT 8.1 and
Windows 10 ARM32). Check every ARM32 file against Surface RT 8.1's DLLs:
`python -I npp-rt\tools\check-pe.py <rt>\bin\llvm-readobj.exe <folder of RT 8.1 System32 DLLs> <files...>`

## Build
```
python -I npp-rt\build\build.py <plain|thinlto|instr|pgo> [--arch arm|x64] [--trust gup.exe --trust nppPluginList.dll]
python -I npp-rt\build\gupbuild.py <wingup source> [--arch arm|x64] [--variant thinlto]
python -I npp-rt\shell\build-shell.py [--arch arm|x64] [--variant thinlto]
python -I npp-rt\plugins\plugall.py --arch arm [--only name,name]      (plugbuild.py / cmakebuild.py, recipes.json)
python -I npp-rt\plugins\make-list.py <plugins out> <download base URL> <nppPluginList> <fetch-log.json>
bash npp-rt/build/chain-arm.sh thinlto plain                          (gup -> shell -> list -> notepad++ in order)
```
`--trust`: Plugins Admin accepts only the gup.exe and nppPluginList.dll whose SHA-256 is built into notepad++.exe
(upstream's sm_sha256 mode), so after a new plugin list notepad++.exe is linked again.

MFC for ARM: `https://aka.ms/vs/17/release/channel` (17.14.45 here) names `VisualStudio.vsman`, the package
catalog. `get-mfc-arm.py` takes `Microsoft.VC.14.44.17.14.MFC.ARM.base` and `...MFC.Headers.base` from it. A recipe
with `"mfc": true` (only XML Tools) then compiles and links against it.

Python plugins (`recipes.d\py.json`): Python 3.14 for ARM32 is Kodi RT's (`F:\kodi-rt\build\pyrel\stage`: `include`,
`libs\python314.lib`, `python314.dll`, copied to `F:\npp-rt\deps\python314-arm32`).
- PythonScript is built from v3.0.27 (`git clone --depth 1 --branch v3.0.27 --recurse-submodules`, recipe `"src"`):
  upstream's list has 2.1, which needs Python 2.7, and there is none for ARM32.
- `plugins\python\boost-python.py` makes the static Boost.Python 1.90 (from `boost_1_90_0.tar.bz2`).
- `plugins\python\stage-lib.py` makes the trimmed standard library.
- pycalc gets its own copy of the runtime, `pycalc314.dll`, because Windows loads `python314.dll` once per process and
  pycalc holds the GIL while it waits for input. That library is made by
  `plugins\pylib-rename.py <deps>\libs\python314.lib <deps>\libs-pycalc314\python314.lib python314 pycalc314`.
- ZenCoding-Python's scripts were Python 2 (2011). `patches\ZenCoding-Python.patch` ports them to Python 3 and
  PythonScript 3:
  - zen coding gets character indexes, while Scintilla positions count bytes;
  - the scripts sit in the plugin folder, and the user's settings in the plugins config folder.
  Test it with `python -I -X utf8 plugins\python\zencoding-test\test_zen.py <source>\ZenCodingPython <temp folder>`
  (51 checks against a stand-in Npp module).

x64: `bash npp-rt/build/chain-arm.sh thinlto plain <base URL> x64`. Its plugin list is upstream's own `pl.x64.json`
(`make-list.py --from-upstream`): the official x64 plugin zips, each checked against the SHA-256 in the list. The
x64 Setup carries x64 builds of the three default plugins (`plugall.py --arch x64 --only mimeTools,NppConverter,NppExport`).

## Plugin runtime: TLS instead of FLS
Every plugin links the C runtime statically, and each runtime copy takes two fiber-local storage indexes.
Windows RT 8.1 and Windows 10 build 15035 have only 128 per process. With all the plugins loaded, the ones after
about the 60th failed with "A dynamic link library (DLL) initialization routine failed". Windows 10 19H1 and later
allow 4080, so the x64 smoke test never showed it.

`plugins\shim\fls2tls.c`, built by `shim_build.py`, is linked into every plugin by plugbuild and cmakebuild.
CMake gets it through both the SHARED and the MODULE release linker flags. It defines the import slots
`__imp_FlsAlloc`, `__imp_FlsFree`, `__imp_FlsGetValue` and `__imp_FlsSetValue`, so the runtime gets TLS (1088
indexes). Rust plugins keep FLS, because Rust std defines its own FLS slots.

That covered only the UCRT. vcruntime looks the FLS functions up with `GetProcAddress` and falls back to TLS when
that fails (`crt\src\vcruntime\winapi_downlevel.cpp`), so each plugin still took one FLS index. Kit 10 ran out at
about the 118th plugin, and the graphics driver loaded afterwards crashed without an index. The shim therefore also
defines `__imp_GetProcAddress`: the four FLS names are "not found", and every other name goes to the real
`GetProcAddress`, which it finds in KERNELBASE's export table. It also defines the plain `GetProcAddress` symbol,
the import thunk. SQLite's static `aSyscall` table refers to it (FingerText2, NppSnippets, NppTags), and without it
the linker pulls kernel32.lib's import member, whose `__imp_GetProcAddress` collides with the shim's. The object's
name carries a hash of the source, so a changed shim is a new path in the CMake link flags, and ninja relinks those
plugins.

Checks:
- No plugin DLL imports `FlsAlloc` or `GetProcAddress` (`llvm-readobj --coff-imports`).
- At run time, count `FlsAlloc` calls with cdb during the x64 smoke test. Set
  `NPPRT_SMOKE_CDB=r $t0=0; bp KERNELBASE!FlsAlloc "r $t0=@$t0+1; gc"; sxe -c "? @$t0; g" epr;` first.
- On a device dump, the 32-bit PEB shows the FLS bitmap at +0x21C (128 bits) and the TLS bitmaps at +0x44 and
  +0x154.

## Plugin crash details
When a plugin's exception reaches Notepad++ ("Plugin Crash", "Plugin Exception"), `NppRtCrash` (patch 0007) adds
the exception code, its C++ type and a thrown text to the message. It writes a minidump of that moment into
`<settings folder>\dumps`.

Notepad++ is built with `/EHsc`, upstream too, so its `catch (...)` around plugin calls never sees an access
violation: one crashing plugin closed the whole program (kit 9, NWScript-Npp in `setInfo`). Patch 0008 runs every
call into a plugin through `NppRtCrash::call`, an SEH `__try` that turns a structured exception into
`NppRtCrash::Crashed`. Covered calls: `isUnicode`, `getName`, `setInfo`, `getFuncsArray`, menu commands,
`beNotified`, and `messageProc`. Notepad++ RT shows the crash message, with the faulting context kept by the
filter for the dump. Then it stops calling that plugin until the next start: otherwise every later notification
would crash again. C++ exceptions reach upstream's handlers as before.
- clang's ARM32 scope tables have the same layout as `cl.exe` for ARM (handler, then begin, end, filter, target,
  all image relative). Checked with `tools\crashtest\seh-arm-check.cpp`.
- On x64, `tools\crashtest\CrashTestAV.cpp` crashes in `setInfo`, at NPPN_READY, on every SCN_UPDATEUI and in its
  command. The test is `tools\crashtest\crash-guard-test.py <x64 test copy>`.

`make-list.py` leaves out a plugin whose upstream entry rules out this Notepad++ version (`npp-compatible-versions`),
as Notepad++ itself skips it then. A build whose version resource differs would slip past Notepad++'s check
(NppSaveAsAdmin, version 0.0.1).

## Plugins and DllMain
A message box in a plugin's DllMain hangs Notepad++ RT on a tablet. The touch keyboard's text service (tiptsf) makes
a COM call from inside that message box. The threads the call needs wait for the loader lock, which DllMain holds,
so the main window never comes up. GOnpp did this at every start when go.exe was missing (kit 8 dump).
`patches\GOnpp-rt.patch` moves its go.exe lookup to the first go command, which also finds go.exe on the PATH and in
`C:\Go\bin`. go fmt, go test and go install run on `.` (Go modules work). The x64 smoke test can't show this hang,
because this server has no touch keyboard. `tools\scan-dllmain-ui.py` lists the plugins that show UI, wait or set up
COM in DllMain; read each hit by hand.

## Plugin fixes from the device tests
- jN (`patches\jN-menus.patch`): jN switches Notepad++'s menus to WM_MENUCOMMAND and took any menu item's data for
  one of its own objects. While a menu is open, Notepad++ RT's dark menus keep their own value in the item data of
  Notepad++'s items, so the first menu click crashed (kit 12). jN now accepts only the items and menus it made.
  Any plugin that reads `dwItemData` from Notepad++'s menus must do the same.
- NppOpenAI (`patches\NppOpenAI.patch`): no API key message at every start; it comes when you ask OpenAI.
- DSpellCheck (`patches\DSpellCheck-shutdown.patch`): it removes its window subclass before it frees its data at
  NPPN_SHUTDOWN. The other order crashed when Notepad++ closed soon after it started.
- NWScript-Npp (`patches\NWScript-Npp-svg.patch`): its SVG resources are not zero terminated. A resource from
  `LockResource` has only `SizeofResource` bytes; never `strlen` it.
- NppVim (`patches\NppVim.patch`): a count has at most 4 digits. A long typed number overflowed and hung the editor.
- NWScript-Npp (`patches\NWScript-Npp-firstrun.patch`): no restart at its first start. It copies its xml files and
  Notepad++ reads them at the next start.
- NppSnippets (`patches\NppSnippets-dark.patch`): it registers its panel with DWS_USEOWNDARKMODE but coloured only
  its list. It now sends NPPM_DARKMODESUBCLASSANDTHEME after registering the panel. Its dialog is made in DllMain, so
  WM_INITDIALOG is too early: the Notepad++ window isn't known yet.

## Plugins menu
Patch 0010 puts Plugins Admin and Open Plugins Folder at the top of the Plugins menu, before the plugins. With 152
plugins the menu is taller than the screen. Windows scrolls such a menu only with the arrows at its ends, so on RT 8.1 /
15035 a WH_MSGFILTER hook in `NppRtDark` turns the wheel into scrolling: it selects the item a few rows past the shown
ones (MN_SELECTITEM scrolls it into view), then selects the item under the pointer again. The shown items come from
`MenuItemFromPoint`, which knows the scroll position; `GetMenuItemRect` gives the places before scrolling. Kit 13 laid
the menu out in columns instead, and they ran off a 1920 px screen.

## Closing while plugins run
A close that comes while Notepad++ calls a plugin, or sends a notification to all of them, waits until that call ends
(patch 0012, `NppRtCrash::Busy`). Before, Notepad++ shut down inside the call, and the plugins after it got
NPPN_READY with the editors already destroyed. NWScript-Npp did this at its first start: it closes Notepad++ from
NPPN_READY to restart it (kit 13: crashes in PipeHat, PythonScript, VirtualFolders). The close button pressed while a
plugin's message box runs inside a notification did the same. `work\close-ready-test.py` sends WM_CLOSE while
ActiveX's question is open at start: before 0012 it left FingerText2 and DSpellCheck dumps and a crash.

## Plugin files and helper programs
Many upstream plugin zips carry files next to the DLL (settings, dictionaries, scripts, help). `plugins\files\`
finds them:
1. `get-upstream-zips.py` downloads the official zips, checked against the list's SHA-256. They are only a
   reference; nothing from them is shipped or run.
2. `cmp-upstream.py` lists what our folders lack.
3. `find-missing.py` finds each file in the plugin's own source.
4. `gen-files-recipes.py` writes `recipes.d\zfiles.json` (`copy` entries, never binaries).

Recipe files merge key by key in name order, and the later file wins. `zfiles.json` must sort last, because its copy
lists already include every earlier one.

A helper program a plugin runs, such as NppSaveAsAdmin's `NppAdminAccess.exe`, is built for ARM32 from its
vcxproj. The recipe names it: `"helpers": [{"project": ..., "exe": ..., "to": ...}]`. plugall builds each one
with `plugbuild.py --helper <exe>`.

`ctags.exe` for NppTags and TagsView is Universal Ctags 6.2.1. Get the v6.2.1 tag source; the release tarball
lacks the win32 files. Build it:

    python -I npp-rt\plugins\ctags\build-ctags.py <source> --arch arm|x64

That builds packcc for the build machine first, which makes the peg parsers. The result lands in
`out\ctags-<arch>`. The recipes copy it with an `{arch}` placeholder in the copy source.

Smoke test, on x64 here:

    python -I npp-rt\tools\plugin-smoke.py <portable folder> <out> [seconds] [--cdb]

It records every dialog at start and at close, and lists the Plugins menu. With `--cdb` (Debugging Tools for
Windows) a crash or heap corruption at close logs all stacks; a hang logs them without `--cdb`. It found the
NppImagePreview hang and the LocationNavigate crash at exit (both patched), and the HTMLTag heap corruption at
unload (open).

## Themes
`python -I npp-rt\branding\make-themes.py <source root>` makes `PowerEditor\src\NppRtTones.h` (the dark mode tones)
and `npp-rt\themes\RT <colour>.xml` (editor themes from upstream's DarkModeDefault.xml).

RT 8.1 / 15035 has no Windows dark mode API, so `NppRtDark` paints what Windows would. Two gaps found on the device:
- 0009: tree views, list views, list boxes and edits in plugin panels get `NppRtDark::themeControl` (dark scroll
  bars) also when upstream skips their theme.
- 0011: the docking splitters paint dark in WM_PAINT and WM_PRINTCLIENT too. Their class brush is light, so a repaint
  that skipped WM_ERASEBKGND showed a light strip beside the editor.
- 0013: the main window paints its background dark in dark mode. Its class brush is the light menu colour, and at
  150 % a 14 px gap between the editor and the Snippets panel showed it (kit 13's strip; not the splitter).
- 0014: list view headers (Plugins Admin) are painted dark, list view check boxes get a dark image list, and tree /
  list views get a dark border. The border's width comes from where the client area starts (`GetWindowInfo` leaves
  the client edge out). List and tree views set their scroll bars again while they paint, so the dark scroll bars are
  painted after every WM_PAINT of those.
- 0016, three fixes:
  - The frame between a window's border and its client area that no scroll bar covers is filled dark. ScrollMarks
    takes room beside the editor's scroll bar (its bar shows with C++) and at 150 % paints only part of it. That
    leftover was the light strip; the earlier main-window fix (0013) wasn't it. Plugins whose subclass comes after
    ours paint over the fill.
  - A dragged scroll bar is painted dark again before each message of Windows' drag loop (message filter
    MSGF_SCROLLBAR), and once more by a 20 ms timer, with the thumb at nTrackPos. Windows draws it classic during
    the drag. This can't be tested with posted messages: the drag needs a real button press.
  - A long menu's scroll arrows sit in the menu window's frame (the client area starts below them), so the dark
    frame covered them. They are drawn there in the accent colour, dim at the end the menu can't scroll to.

## Icons
`NppRT-icons.dll` (resource only, next to notepad++.exe) holds the program icon and the file type icons in every
look: the eight RT colours of `make-themes.py`, then Classic (the original icon). Colour c has the program icon at
resource id (c + 1) * 100 + 99 and file type icon n at (c + 1) * 100 + n. The types are listed in
`branding\filetypes.py`, and the numbers must stay the same.

    python -I npp-rt\branding\build-icons.py --arch arm|x64

That runs `make-icon-sets.py` into `out\icons-gen`, then links `out\icons-<arch>\NppRT-icons.dll` (rc.exe +
lld-link /NOENTRY). The chain does it after the shell DLL. `make-icon-sets.py`:
- The program icon is upstream's `icons\npp.ico`. Its green shades (hue 55-175, saturation 0.2 and more) take the
  colour's hue, and their saturation is multiplied by the colour's.
- The chameleon comes from upstream's About picture. Long straight dark runs are cut (the drawn page, the letters'
  stems), the shape connected to the green is kept, and the white areas it encloses (the eyes) are filled back in.
- `fileicons.exe` (GDI+, built for the build machine from `fileicons.cpp`) draws the file type icons: a page with
  pale blue ruled lines, a band in the colour, the type's label from 32 px, and the chameleon from 48 px.
- File icons stop at 128 px; 256 px would triple the DLL's 5.7 MB. Flat fills keep the PNG images small.
- `sheet.py` makes a preview sheet.

Setup's look also picks the icons: the shortcuts, the "Open with" types (each type gets its icon), Default Programs
and the uninstall entry point into the DLL. It writes `HKCU\Software\Notepad++ RT\IconColour`, and the wizard shows
the program icon in the chosen colour. NppShellRT.dll reads IconColour for its menu icon. Patch 0015
(`NppRtIcons`): Notepad++ RT sets its window icon from the look (an RT tone with dark mode on, else Classic). In the
copy Setup installed (`Path` is its folder), it re-points those registry values, the shortcuts and taskbar pins when
the colour changes, as 7-Zip RT's file manager does. `work\icon-setup-test.py` runs that round trip on x64: install in
blue, switch to teal, uninstall (33 checks).

## Package and Setup
```
python -I npp-rt\package\make-package.py arm <build> <version> <dest> --plugins <dir> --updater <gup bin> --shell <NppShellRT.dll>
powershell -File npp-rt\installer\build-installer.ps1 -Package <folder> -Version <version> -Flavor arm32
```
`installer\Setup.cs` is made from 7-Zip RT's Setup.cs by `installer\make-setup-cs.py` (same safety code).
`tools\setup-test.ps1` does a silent install / uninstall round trip.
`tools\touch-test.py <notepad++.exe> <out> [old]` checks touch with injected input:
- press and hold opens the editor, tab and status bar menus;
- a tap moves the caret, and a swipe scrolls.

Injected input needs an active desktop. In a disconnected remote session the test posts the right-click messages that
a press and hold turns into.

## PGO (the release build)
```
python -I npp-rt\build\build.py instr --arch arm                  instrumented notepad++.exe
python -I npp-rt\plugins\plugall.py --arch arm --variant instr    instrumented plugins
bash npp-rt/kit/make-pgo-kit1.sh                                  portable copy + npp-trainer.exe + samples
python -I npp-rt\pgo\pgo-merge.py <the pgo folder from the tablet> notepad++.profdata + plugins\*.profdata
bash npp-rt/build/chain-arm-pgo.sh                                gup, shell, plugins pgo, list, notepad++ pgo
```
The profiles of the release are in `pgo\profiles` (see `pgo\README.md`). x64 is the same with `--arch x64` and the
trainer run on a PC.

## Release
```
bash npp-rt/package/make-release.sh 8.9.9.1    deliver\release-8.9.9.1: Setups, portable zips, SHA256SUMS.txt, notes
```
GitHub renames release files whose names have other characters than letters, digits, `.`, `-` and `_`, so the files
are `Npp-RT-Setup-<version>-<cpu>.exe` and `Npp-RT-<version>-<cpu>-portable.zip`, and the plugin zips have `+` as `p`
(`Linterpp`). The update check finds the Setup by the end of its name, `-RT-Setup-<tag>-<cpu>.exe`. The plugin zips
of Plugins Admin have their own repository, github.com/hamed7ir/npp-rt-plugins (a release per version, the list's
base URL `.../npp-rt-plugins/releases/download/<version>`), so the app's release has only its five files: 152 zips
there would bury the Setups (GitHub lists release files by name). `kit\publish-plugins.ps1` puts the zips up,
`kit\publish-release.ps1` the source branch, the tag and the Setups.

## Poster
The README poster `branding\poster-8.9.9.1.png` (2880x1200) is `branding\poster\poster.html` (7-Zip RT's layout,
1920x800 CSS) rendered at 1.5x by headless Chrome: `python -I npp-rt\branding\make-poster.py <out.png> <new
profile folder>`. Its screenshots and icon pictures come from the x64 release build:
`python -I -X utf8 npp-rt\tools\poster-shots.py <x64 portable folder> <x64 Setup> <release notes> <icon sets
(make-icon-sets.py output)> <work folder> npp-rt\branding\poster` (window messages and PrintWindow only; the
editors in purple and teal, the rt look of RT 8.1 with its right-click menu, Preferences > Dark Mode, Setup).

## Test switches
- `NPPRT_OLD_DARKMODE=1`: dark mode as on RT 8.1 / 15035 (no Windows dark mode API), on any Windows.
- `NPPRT_UPDATE_URL`, `NPPRT_UPDATE_TAG`: the update check against another URL / as another version.
  `tools\update-check-test.py <x64 Setup> <test folder>` installs the Setup, serves fake releases on 127.0.0.1 and
  checks which Setup names the check finds (and that it refuses names with a path); then it uninstalls.
