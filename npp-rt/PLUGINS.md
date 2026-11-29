# notepad++ rt plugins

upstream's plugins admin list has 275 plugins. this is where each one is for arm32.

- built: 152. they are in the arm32 plugin list of plugins admin.
- later: 0. they could work, they need more work first.
- not possible: 123. the reason is next to each one.

the three plugins upstream ships (mime tools, converter, nppexport) come with setup.
this list is for arm32. on x64, plugins admin shows upstream's own x64 plugin list.

## built

| plugin | version | note |
|---|---|---|
| Customize Toolbar (_CustomizeToolbar) | 5.3 |  |
| ActiveX Plugin (ActiveX) | 1.1.8.7 |  |
| AnalysePlugin | 1.13.49.0 |  |
| BAT Path IntelliSense (BatPathIntelliSense) | 0.1.0 |  |
| BetterMultiSelection | 1.5 |  |
| BigFiles - Open Very Large Files (BigFiles) | 0.1.3 |  |
| Blitz Search (BlitzSearch) | 1.0.0.6 |  |
| CollectionInterface | 1.3.0 |  |
| Columns++ (ColumnsPlusPlus) | 1.3.3 |  |
| ColumnTools | 1.4.5.1 |  |
| Comment Wrap | 1.0.0.7 |  |
| Comment Toggler (CommentToggler) | 1.0.0.0 |  |
| ComparePlus | 3.0.0 | compare works. compare to git or svn needs git2.dll and sqlite3.dll, which are not built for arm32 yet. |
| Compose | 1.1.1 |  |
| Dark Mode C (dark_mode_C) | 1.0.3 |  |
| DoxyIt | 0.4.4 |  |
| DSpellCheck | 1.5.0 |  |
| Dual Scrollbars (DualScrollbars) | 1.1.0 |  |
| ElasticTabstops | 1.5.0 |  |
| Emoji Description (EmojiDescription) | 0.4.17 |  |
| exec++ | 0.5.0 |  |
| Explorer | 1.9.9.0 |  |
| Falling Bricks (FallingBricks) | 1.1.0.0 |  |
| File Switcher (FileSwitcher) | 1.0.3.0 |  |
| Datamodder File Tools (FileTools) | 1.3.1.7 |  |
| FingerText2 | 26.6.15 |  |
| FixParser | 0.1.3 |  |
| folderpad++ | 1.2.0 |  |
| Folding Line Hider (FoldingLineHider) | 1.1 |  |
| Notepad++ Syntax Plugin for Foresight Platform Fore (ForeLexer) | 1.1.0 |  |
| Datamodder SQL Formatter (FormatSQL) | 1.3.2.18 |  |
| Fixed-width Data Visualizer (FWDataViz) | 2.6.7.0 |  |
| GEDCOM Lexer (GedcomLexer) | 0.5.0.170 |  |
| GitHub Repo Viewer (GitHubRepoViewer) | 1.1 |  |
| GitSCM | 1.4.10.1 |  |
| GOnpp | 1.2.0.0 | its go commands need go.exe, a go build for windows/arm (go 1.23 has that port). patched: it looks for go.exe only when you run a go command (upstream showed a message box in dllmain at every start, and that hung notepad++ rt on a tablet), and it finds go.exe on the path and in c:\go too. |
| GotoLineCol | 2.4.5.1 |  |
| HEX-Editor (HexEditor) | 0.9.14.0 |  |
| HiddenLexers | 1.0.0 |  |
| HLASM Lexer - Column-Aware Syntax Highlighting (HLASMLexer) | 1.1.1 |  |
| HTML Tag (HTMLTag) | 1.6.1.0 |  |
| Indent By Fold (IndentByFold) | 0.7.3 |  |
| Input Sequence (InputSequence) | 1.5.2.0 |  |
| jN Notepad++ Plugin (jN) | 2.2.190.21986 |  |
| JSTool (JSMinNPP) | 25.11.16 |  |
| JSON String Converter (JsonStringConverter) | 1.0.0.0 |  |
| Language Selector (Language_Selector) | 1.2.0.0 |  |
| Light Explorer (LightExplorer) | 2.0.0.0 |  |
| Linter | 0.1.0.0 |  |
| Linter++ | 1.0.3.0 |  |
| LLM Assistant (LLMAssistant) | 1.2 |  |
| Location Navigate (LocationNavigate) | 0.4.8.1 |  |
| LuaScript | 0.12 |  |
| Markdown Table Editor (MarkdownTableEditor) | 11.2.0 |  |
| Mime tools (mimeTools) | 3.2 |  |
| MultiClipboard | 2.1.0.0 |  |
| MultiReplace | 6.2.0.38 |  |
| NativeLang | 1.1.0.0 |  |
| NestedDSV Data Visualizer (NestedDSV) | 1.1.0.1 |  |
| NewFileBrowser | 0.1.3 |  |
| NppAIAssistant | 0.2.0.6 |  |
| Auto Detect Indention (nppAutoDetectIndent) | 2.3 |  |
| NppAutoIndent | 1.2.0.0 |  |
| Notepad++ bplist plugin (NppBplistPlugin) | 3.0.0.0 |  |
| Chinese Converter (NppChineseConverter) | 1.0.3 |  |
| Color Picker (NPPColorPicker) | 1.0.1 |  |
| Npp Converter (nppConverter) | 4.7 |  |
| NppCrossCheck | 1.3.0.0 |  |
| NppCrypt (nppcrypt) | 1.0.1.6 |  |
| NppNetNote (NppDocShare) | 0.2.0.0 |  |
| EditorConfig (NppEditorConfig) | 0.4.0 |  |
| NppEventExec | 0.9.0 |  |
| NppExec | 0.8.12.1 |  |
| NppExport | 0.4.0.0 |  |
| NppFavorites | 1.0.0.1 |  |
| NppFoldTail | 0.12.0 |  |
| NppFTP | 0.29.15 |  |
| GDI Emoji (NppGdiEmoji) | 0.3.1.0 |  |
| NppImagePreview | 1.0.0 |  |
| Java Plugin (NppJavaPlugin) | 0.4.1 |  |
| JSON Viewer (NPPJSONViewer) | 2.2.1.0 |  |
| NppJumpList | 1.2.2 |  |
| LDAP Formatter (NppLdapFormatter) | 1.0.0 |  |
| Markdown Features (NppMarkdownFeatures) | 1.0.1 |  |
| NppMarkdownNext | 1.0.0 |  |
| NppMenuScripts | 1.2.1.0 |  |
| NppOpenAI | 0.5.0.0 | needs an openai api key in its config (plugins > nppopenai > edit config). patched: without a key it says so when you ask openai, not at every start. |
| Open File In Solution (nppplugin_ofis2) | 3.0.1 |  |
| Solution Hub (nppplugin_solutionhub) | 3.0.1 |  |
| Solution Hub UI (nppplugin_solutionhub_ui) | 3.0.1 |  |
| Solution Tools (nppplugin_solutiontools) | 3.0.1 |  |
| Tortoise SVN (nppplugin_svn) | 3.0.1 |  |
| Notepad++ Plugin Demo (NppPluginDemo) | 4.5 |  |
| NppPluginOpenHost | 1.1.0.0 |  |
| Notepad++ Plugin Template (NppPluginTemplate) | 4.4 |  |
| NppPrintPreview | 1.0.1 |  |
| Quick Color Picker + (NppQCP) | 2.0 |  |
| NppRestoreCursorPosition | 1.0.0 |  |
| RGA ISA Compiler (NppRgaIsaPlugin) | 1.0.0.0 |  |
| NppS3 | 1.0.0 |  |
| Snippets (NppSnippets) | 1.7.1 | patched: the panel follows notepad++'s dark mode (its library box and filter field stayed white; upstream too). |
| NppStripIpAndHost | 1.0.0 |  |
| NppTags | 0.9.1 | ctags.exe is universal ctags 6.2.1, built for arm32 by notepad++ rt (npp-rt/plugins/ctags/build-ctags.py). |
| Task List (NppTaskList) | 2.7 |  |
| NppTextFX2 (NppTextFX) | 2.0.3 |  |
| NppTextViz | 0.4.3 |  |
| NppTranslator | 1.0.0.0 |  |
| NppVim | 1.14.4.0 | vim keys are on from the start (plugins > nppvim > toggle vim mode switches them off). patched: a count has at most 4 digits; a long number typed in normal mode overflowed it and the editor moved up 403 million lines (kit 11 hang). |
| XML Tree (NppXmlTree) | 1.1.0 |  |
| NppZenHankaku | 1.0.0 |  |
| NWScript Tools (NWScript-Npp) | 1.2.0.2300 |  |
| NX ASCII Database Helper (NX_ASCII_Database_Helper) | 3.0.0 |  |
| OCaml Lexer (OCamlLexer) | 1.0.0 | the ocaml lexer works. olint.exe (the ocaml linter it can run) has no arm32 build. |
| Papyrus Script Lexer (Papyrus) | 1.2.2.354 |  |
| PersianKit - RTL & Vazirmatn (Persian) (PersianKit) | 1.3.1 |  |
| PipeHat | 2.5.1 |  |
| Pork to Sausage (pork2sausage) | 2.6 |  |
| pycalc | 1.0.0 | its own copy of python 3.14 (pycalc314.dll), so it runs next to pythonscript without sharing its interpreter. |
| Python Indent | 1.0.0.5 |  |
| PythonScript | 3.0.27.0 | pythonscript 3.0.27 (upstream's beta) with python 3.14 from kodi rt. there is no python 2.7 for arm32, so python 2 scripts need changes. |
| Reverse Lines (qkNppReverseLines) | 1.0.0.0 |  |
| QuickText | 0.2.5.1 |  |
| RAScript | 0.4.1 |  |
| Datamodder Regex Viewer (RegexViewer) | 1.3.1.1 |  |
| RestApiToText | 1.4.0.1 |  |
| rustnpp | 1.0.2 |  |
| ScrollMarks | 1.1.0 |  |
| SecurePad | 2.4 |  |
| Select N' Launch (selectNLaunch) | 2.2 |  |
| SelectQuotedText | 1.1.0 |  |
| Select to Clipboard (SelectToClipboard) | 1.0.3 |  |
| Session Manager (SessionMgr) | 1.4.4 |  |
| Simplify Json (SimplifyJson) | 1.0.1 |  |
| SpeechPlugin | 0.4.0.0 |  |
| SQL Column Highlighter (SqlColumnHighlighter) | 1.0.4.0 |  |
| StayAwake (StayAwake_NPP) | 1.5.0.0 |  |
| SurroundSelection | 1.4.1 |  |
| TagsView | 1.0.3 | ctags.exe is universal ctags 6.2.1, built for arm32 by notepad++ rt (npp-rt/plugins/ctags/build-ctags.py). |
| TC Syslog Finder (TCSyslogFinder) | 1.1.0 |  |
| Tidy2 | 0.2 |  |
| TidyText | 1.2.0.0 |  |
| URL Encode/Decode Plugin (urlPlugin) | 1.2.0.0 |  |
| Virtual Folders (VirtualFolders) | 1.0.4 |  |
| Visual Studio Line Copy (VisualStudioLineCopy) | 1.0.0.2 |  |
| VSCode Keymap NPP (VSCodeKeymapNpp) | 0.2.0 |  |
| Window Manager (WindowManager) | 1.2.2.0 |  |
| XBrackets Lite (XBrackets) | 2.0.4 |  |
| XML Tools (XMLTools) | 3.1.1.13 |  |
| xsvViewer++ (xsvViewer) | 1.0.1.0 |  |
| YamlProperties | 0.5.0 |  |
| YANG Tree View (YangTreeView) | 1.0.0 |  |
| Zen Coding - Python (ZenCoding-Python) | 0.7.0.1 | its python 2 scripts (2011) ported to python 3 for pythonscript 3 (plugins\python\zencoding-test: 51 checks). needs pythonscript. |

## not possible

| plugin | version | note |
|---|---|---|
| 3P - Progress Programmers Pal (3P) | 1.8.8 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| AndroidLogger | 1.4.3.4 | an old scintilla lexer without lexilla's createlexer; notepad++ 8.4 and later refuse it (upstream's builds too). |
| Another Markdown (AnotherMarkdown) | 0.1.12 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| AutoCodepage | 1.2.7 | written in delphi. no compiler makes arm32 windows desktop code. |
| AutoEolFormat | 1.0.4 | written in delphi. no compiler makes arm32 windows desktop code. |
| AutoSave | 2.0 | no source code published (binary only). |
| ActivityWatch (AwWatcherNPP) | 1.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Bookmarks@Dook (BookmarksDook) | 4.1.2 | no source code published (binary only). |
| BracketsCheck | 1.2.2 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Bunyan Log Viewer (BunyanLogViewer) | 1.0.0 | its source repository is gone. |
| CADdyTools | 1.1.3.7 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| CalcStudio for Oracle EPM (CalcStudioEPM) | 0.15.5.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Code Alignment (CodeAlignmentNpp) | 14.1.107 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Code::Stats (CodeStats) | 1.1.1 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Don Rowlett Color Picker (ColorPicker) | 2.3 | written in delphi. no compiler makes arm32 windows desktop code. |
| CompressedFileViewer | 5.1.1 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| CS-Script - C# Intellisense (CSScriptNpp) | 2.0.14.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| CSV Lint (CSVLint) | 0.4.9 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| CsvQuery | 1.2.9 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| CSV Visual Editor (CsvVisualEditor) | 1.0.1 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| CustomLineNumbers | 1.1.10 | written in delphi. no compiler makes arm32 windows desktop code. |
| Dark Theme Mode (DarkTheme) | 1.0 | no source code published (binary only). |
| DBGp (dbgpPlugin) | 0.14.2.1 | written in pascal/delphi. no compiler makes arm32 windows desktop code. |
| deckcheck | 0.2.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Discord Rich Presence (DiscordRPC) | 2.1.711.1 | talks to the discord app, which has no arm32 build. |
| DraftSync | 0.1.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| EnhanceAnyLexer | 1.4.1 | written in v. no arm32 windows v compiler. |
| ERP Helper (ERPHelper) | 1.1.2 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| ExtSettings | 1.3.1 | written in delphi. no compiler makes arm32 windows desktop code. |
| FileFinder | 0.3 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| FingerText | 0.5.60 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Gmod Lua Lexer (GmodLua) | 1.5 | an old scintilla lexer without lexilla's createlexer; notepad++ 8.4 and later refuse it (upstream's builds too). |
| Graph Builder (GraphBuilderLaz) | 1.3.9 | written in pascal/delphi. no compiler makes arm32 windows desktop code. |
| GrepBugs (GrepBugsPluginNpp) | 1.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| HTML Tag (HTMLTag_unicode) | 1.6.1.0 | the same plugin as htmltag (its old 32-bit name); arm32 has htmltag. |
| HugeFiles | 0.4.1 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| ImgTag | 2.0.1 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| JSFunctionViewer | 1.1.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| JSLint (JSLintNpp) | 0.8.3.119 | needs a 2010 v8 library that its source does not include, and fetches jslint at run time. |
| JavaScript Map Parser (JsMapParser.NppPlugin) | 4.2 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| JsonL Simple Formatter (JsonLSimpleFormatter) | 1.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| JSON Tools (JsonTools) | 8.6 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| LanguageHelp | 1.7.5.0 | no source code published (binary only). |
| lexamples | 1.0.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Linefilter3 | 1.0.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| LogRAM (LogRAM.Npp) | 1.5.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| MahiMarkD++ | 0.1.0 | rust, but a webview2 viewer: its webview2-com crate needs microsoft's webview2 loader, which has no arm32 build. |
| Markdown with Mermaid (Markdown_with_Mermaid) | 1.4.1 | needs webview2. there is no webview2 on rt. |
| MarkdownReader | 0.1.0 | needs webview2. there is no webview2 on rt. |
| MarkdownViewer++ (MarkdownViewerPlusPlus) | 0.8.2 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| MarkLens | 0.1.2 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| MD Notepad (mdnotepad) | 1.0.1 | needs webview2. there is no webview2 on rt. |
| MenuIcons | 2.0.7 | no source code published (binary only). |
| Merge files in one | 1.2.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Mermaid Viewer (MermaidViewer) | 1.1.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| MoarFavorites | 0.0.2 | no source code published (binary only). |
| MusicPlayer (MusicPlaye_1.0.11x86r) | 1.0.0.3 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| MusicPlayer (MusicPlayer_1.0.11x64) | 1.0.0.3 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| MZC8051 | 0.0.1 | it runs MZC8051.exe, the author's 8051 compiler and simulator, whose source is not published. |
| NavigateTo | 2.7.1.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Modern Markdown viewer (NMD) | 1.0.0 | needs webview2. there is no webview2 on rt. |
| NotepadStarterPlugin | 2.3.3.0 | it replaces windows' notepad.exe for the official notepad++ (an image file execution options entry in hklm, written by its own NotepadStarter.exe on every start). notepad++ rt's setup has "open with" instead. |
| Npp Highlighter (Npp-Highlighter) | 1.0.0.1 | upstream's plugin list marks 1.0.0.1 for notepad++ 8.5 and older, so notepad++ 8.9 skips it at start (kit 9: never loaded). |
| npp.Connections (npp.connections) | 1.1.0 | written in pascal/delphi. no compiler makes arm32 windows desktop code. |
| NppCalc | 1.5 | written in delphi. no compiler makes arm32 windows desktop code. |
| NppESPHome | 1.0.26 | written in pascal/delphi. no compiler makes arm32 windows desktop code. |
| NppFormatter | 0.4.0 | needs node.js, ruff and clang-format at run time; none of them exist for arm32. |
| F# Interactive (NPPFSIPlugin) | 0.2.3.4 | written in pascal/delphi. no compiler makes arm32 windows desktop code. |
| NppGist | 1.5.1.35 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| NppGTags | 5.2.0 | needs gnu global's gtags and global programs; they are not built for arm32 yet. |
| NppGZipFileViewer [Deprecated] (NppGZipFileViewer) | 4.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| NppHash (NppHasher) | 1.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Markdown Panel (NppMarkdownPanel) | 0.9.3 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| NppMenuSearch | 0.9.7 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Multi-Search (NppMultiSearch) | 0.1.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| NppQrCode (NppQrCode32) | 0.0.0.4 | written in pascal/delphi. no compiler makes arm32 windows desktop code. |
| NppQrCode (NppQrCode64) | 0.0.0.4 | written in pascal/delphi. no compiler makes arm32 windows desktop code. |
| npp Random String Generator (nppRandomStringGenerator) | 1.9.11 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| NppRegExTractor (NppRegExTractorPlugin) | 2.1.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Save as admin (NppSaveAsAdmin) | 1.0.211 | upstream's plugin list marks it for notepad++ 8.6.4 and older, and notepad++ 8.6.5+ refuses the official build. ours has version 0.0.1 in its resource, so notepad++ rt loaded it anyway (kit 9); it hooks file saving, so it stays out. |
| Automation Scripts (NppScripts) | 2.0.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| TFS Work Item (NppTFS) | 1.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| ToolBucket (NppToolBucket) | 1.10.6622.41336 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| NppTranslatePanel | 0.3.5.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| NppUISpy | 1.2 | written in pascal/delphi. no compiler makes arm32 windows desktop code. |
| NppVoicePlugin | 1.5 | no source code published (binary only). |
| Npp Xml Treeview (NppXmlTreeviewPlugin) | 2.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| OpenSelection | 1.1.3.0 | no source code published (binary only). |
| Expression calculator (PlanetCNCNpp32) | 3001.21.1125.1 | no source code published (binary only). |
| Expression calculator (PlanetCNCNpp64) | 3001.21.1125.1 | no source code published (binary only). |
| PlantUML Viewer (PlantUmlViewer) | 1.10.0.14 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Poor Man's T-Sql Formatter (PoorMansTSqlFormatterNppPlugin) | 1.6.13.31502 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Preview HTML (PreviewHTML) | 1.4.8.0 | written in pascal/delphi. no compiler makes arm32 windows desktop code. |
| PyNPP | 1.2 | runs python.exe; there is no arm32 python to run. |
| Datamodder Query Files (QueryFiles) | 1.3.1.4 | runs duckdb.exe, which has no arm32 build. |
| QuickOpenPlugin | 1.1 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Random Values (RandomValuesNppPlugin) | 0.3 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| RDMD for Notepad++ (English) (rdmd-en-x64) | 0.1.0.2 | written in d. no arm32 windows d compiler. |
| RDMD for Notepad++ (English) (rdmd-en-x86) | 0.1.0.2 | written in d. no arm32 windows d compiler. |
| RDMD for Notepad++ (Japanese) (rdmd-ja-x64) | 0.1.0.2 | written in d. no arm32 windows d compiler. |
| RDMD for Notepad++ (Japanese) (rdmd-ja-x86) | 0.1.0.2 | written in d. no arm32 windows d compiler. |
| Redis (RedisPlugin) | 1.0.2 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Regex Trainer (RegexTrainer) | 1.2.0 | no source code published (binary only). |
| Remove Duplicate Lines | 1.3.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| RunMe | 1.6.1.0 | no source code published (binary only). |
| SherloXplorer | 0.3 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Shtirlitz (ShtirlitzNppPlugin) | 1.1.2 | no source code published (binary only). |
| Source Cookifier (SourceCookifier) | 0.7.3 | a .net plugin (c#, dllexport); the native part is only ctags. |
| Spell-Checker (SpellChecker) | 1.3.3.0 | needs aspell, which has no arm32 build. dspellcheck (built) is the spell checker for arm32. |
| SQLinForm (SQLinFormNpp) | 26.11.22.1 | closed source (java). |
| SQLinForm (SQLinFormNpp64) | 26.11.22.1 | closed source (java). |
| TagLEET | 1.3.2.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| TakeNotes | 1.2.7.0 | no source code published (binary only). |
| TopMost | 1.4.2.0 | no source code published (binary only). |
| Translate | 3.1.1.0 | used the old microsoft translator soap service, which is shut down. |
| TreeSitter (TreeSitterLexer) | 1.4.3 | its languages are about 60 separate tree-sitter grammar projects that upstream compiles into dlls. none are built for arm32 yet, so it would highlight nothing. |
| TroiaLens | 0.1.4.5 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| Virtual Tab Groups (VirtualTabGroups) | 1.0.0 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| WakaTime | 5.1.1 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| WebEdit | 2.8.1.2 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| WLangLexer | 4.1.0.16 | an old scintilla lexer without lexilla's createlexer; notepad++ 8.4 and later refuse it (upstream's builds too). |
| XML Navigator (XMLNavigator) | 1.4 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
| XPatherizerNPP | 2.10 | a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not. |
