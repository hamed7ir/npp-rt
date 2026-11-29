notepad++ rt - device test kit 18

kit 18 = kit 17 + the plugins admin fix. same pgo build, only the updater and the plugin list changed.

what was wrong
- plugins admin said "plugin package hash mismatched" for every plugin. the zips were not broken: they are not on
  github yet (the 8.9.9.1 release is not published). github sent its "not found" page, and the updater checked
  the hash of that page. "found: 0019dfc4..." is the hash of the text "Not Found".

what is new since kit 17
- the updater: when a download fails (404 and other errors) it says so now, "the requested url returned error:
  404", and installs nothing. no more hash mismatched for a missing file.
- 3 zip names had a "+" in them (linter++, exec++, folderpad++). github changes such names when you upload them,
  so their links would not work. they are linterpp, execpp, folderpadpp now.

0. publish the plugin zips (on the server)
   - double-click F:\npp-rt\deliver\publish-plugins-8.9.9.1\publish-plugins.cmd
   - it makes the repository hamed7ir/npp-rt (if it is not there), the pre-release 8.9.9.1 with the 152 zips,
     then downloads every zip through its public link and checks it, like plugins admin does.
   - a pre-release is not "latest" on github, so the update check in notepad++ rt does not see it.
1. setup
   - install Notepad++-RT-Setup-8.9.9.1-arm32.exe over kit 17.
   - if you start plugins admin before step 0: an install must say "error: 404" now, not hash mismatched.
2. plugins admin (after step 0)
   - plugins > plugins admin > available: install nppvim, linter++ and 2 or 3 more at once. notepad++ closes,
     the updater installs them (windows may ask for admin rights), notepad++ starts again.
   - the plugins must be in the plugins menu, and in plugins admin > installed.
   - installed: remove one of them. after the restart it must be gone.

send back
- does install and remove work
- screenshots of any error box
- the dumps, if anything crashed (dumps-on.cmd as administrator, do it once more, dumps-off.cmd, send "dumps")
