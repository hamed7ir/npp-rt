notepad++ rt - pgo kit 1

this kit collects the profiles for the pgo build. it is a portable notepad++ rt with all plugins, but notepad++.exe
and the plugins are built with counters in them (an "instrumented" build). it is slower than kit 16, that is normal.
each time notepad++ closes it writes what ran into the "pgo" folder next to notepad++.exe: one file for notepad++
itself, and a folder with one file per plugin. the pgo build then makes the parts that ran fast, in notepad++ and in
every plugin that got enough use. the more of it runs, the better.

it has everything from kit 16, and the purple icon for notepad++.exe itself.

1. unzip to a new folder (not over kit 16), on the tablet's own disk. it needs about 1 gb free.
2. open the folder "Notepad++ RT PGO" and run npp-trainer.exe.
   - it starts notepad++ rt by itself a few times and goes through almost everything: typing, the edit menu, find
     and replace, marks and bookmarks, views and panels, macros, all preferences pages, the style configurator,
     the dialogs, the menus, encodings, big files, every language, files of ~90 languages, dark and light mode,
     all the colours. then once with all the plugins: it runs the plugins' own commands too (their settings and
     about windows, their text tools on a copy of a sample file, their panels). it leaves out commands that sound
     like internet, running programs, deleting, saving or files, and the plugins that run scripts or talk to a
     server (nppftp, nppexec, pythonscript, luascript, jn, the ai ones, s3 ...).
   - it takes about an hour. leave the tablet alone meanwhile: no keyboard, mouse or touch on notepad++. windows
     open and close by themselves, message boxes get answered by themselves (no, cancel or ok). that is the trainer.
   - if a plugin command makes notepad++ crash, the trainer starts it again and goes on after that command.
   - it uses the clipboard, so keep nothing there you need.
   - it never touches your own notepad++ rt settings or files: it works with its own settings and copies of its
     sample files in "pgo-work".
   - when it says done, press enter.
3. then use this notepad++.exe yourself for a while, the way you normally do: open your own files, use the plugins
   you use, search, edit, save, switch colours. close it when you are done. you can start it as many times as you
   like, each start adds its own files to "pgo". this is what makes your plugins fast, the trainer can only guess.
4. zip the "pgo" folder (next to notepad++.exe) and send it to me. it can be a few hundred mb, the zip is much
   smaller. it has the profiles (.profraw) and the trainer's log. "pgo-work" is not needed.

if something goes wrong
- if the trainer stops, hangs or a window stays open for minutes: take a screenshot of the trainer window, close it,
  and send the pgo folder anyway.
- if notepad++ crashes while you use it: like kit 16, run dumps-on.cmd as administrator, do it once more, then
  dumps-off.cmd, and send the "dumps" folders too.

send back
- the pgo folder, zipped
- screenshots of anything that looked wrong
