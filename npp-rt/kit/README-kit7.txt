notepad++ rt - device test kit 7

what is new since kit 6
- npptags and tagsview are back: they come with ctags.exe now (universal ctags 6.2.1, built for arm32).
- 154 plugins in the list now.
- everything else is like kit 6 (the plugin files, the two fixes when notepad++ closes).
- if you already tested kit 6, test only npptags and tagsview here. if not, use kit 6's tests too.

1. setup
   - run Notepad++-RT-Setup-8.9.9.1-arm32.exe, pick a look, install. if kit 6 is installed, it updates it.
2. portable copy with all 154 plugins (folder "Notepad++ RT portable with all plugins")
   - tagsview: open a c, python or ini file. plugins > tagsview > tagsview opens its panel. it lists the
     functions, classes or sections. double click one: the caret jumps there.
   - npptags: open a file in a folder with some sources. plugins > npptags > generate tags database, then
     show tags tree. put the caret on a function name and use jump to tag.
   - close notepad++ rt. it must close without a message (htmltag is still the suspect if windows says it stopped).
3. uninstall: settings > apps (or control panel > programs) > notepad++ rt > uninstall.

send back
- screenshots of the tagsview panel and of any error
- which plugins still do not work, and what they do
