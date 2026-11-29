# plugin sources

where the source of each plugin in the arm32 plugin list comes from. github ones: the repository at that commit
(shallow clone, with submodules). off-github ones: as named (sourceforge files or svn, the author's site), the
survey of 2026-11-26. our changes are the patches next to this file (`patches/`), the build settings are the
recipes (`recipes.d/`).

| plugin | version | source | our patch |
|---|---|---|---|
| _CustomizeToolbar | 5.3 | SF npp-customize Files: CustomizeToolbar_5_3_Source.zip | `patches/_CustomizeToolbar.patch` |
| ActiveX | 1.1.8.7 | SF nppactivexplugin Files: source_zipped/ActiveX_Source_1_1_8_7.zip | `patches/ActiveX.patch`, `patches/ActiveX-RegisterActiveX.patch` |
| AnalysePlugin | 1.13.49.0 | SF svn https://svn.code.sf.net/p/analyseplugin/code/trunk (r54) | `patches/AnalysePlugin.patch` |
| BatPathIntelliSense | 0.1.0 | github.com/nicehero/NppBatPathIntelliSense at 89be344e4a (v0.1.0) | - |
| BetterMultiSelection | 1.5 | github.com/dail8859/BetterMultiSelection at 4c63c6dd8e (v1.5) | - |
| BigFiles | 0.1.3 | github.com/superolmo/BigFiles at 3196c9eab5 (its default branch) | - |
| BlitzSearch | 1.0.0.6 | github.com/Natestah/BlitsNppPlugin at 9527bf43bb (v1.0.0.6) | - |
| CollectionInterface | 1.3.0 | github.com/pryrt/NppPlugin-CollectionInterface at 8136de3249 (v1.3.0) | `patches/CollectionInterface.patch` |
| ColumnsPlusPlus | 1.3.3 | github.com/Coises/ColumnsPlusPlus at 2e3140e38e (v1.3.3) | - |
| ColumnTools | 1.4.5.1 | github.com/vinsworldcom/nppColumnTools at e7c4d6fe2d (1.4.5.1) | `patches/ColumnTools.patch` |
| Comment Wrap | 1.0.0.7 | SF kered13-notepad-plugins hg code (web tree, tip) | `patches/Comment Wrap.patch` |
| CommentToggler | 1.0.0.0 | github.com/ScienceDiscoverer/CommentToggler at 6015a12a08 (1.0.0) | - |
| ComparePlus | 3.0.0 | github.com/pnedev/comparePlus at f85bbb70ff (its default branch) | - |
| Compose | 1.1.1 | github.com/Coises/Compose-for-NotepadPlusPlus at 92e427968c (v1.1.1) | `patches/Compose.patch` |
| dark_mode_C | 1.0.3 | github.com/pullitall/Notepadpp-light-dark-switch-and-automatic-switch-based-on-location at 8c04f5f913 (v1.0.3) | - |
| DoxyIt | 0.4.4 | github.com/dail8859/DoxyIt at bcef24a32b (v0.4.4) | `patches/DoxyIt.patch` |
| DSpellCheck | 1.5.0 | github.com/Predelnik/DSpellCheck at e214b5795d (v1.5.0) | `patches/DSpellCheck.patch`, `patches/DSpellCheck-shutdown.patch` |
| DualScrollbars | 1.1.0 | github.com/SaiyajinK/Dual-Scrollbars-for-Notepad-Plus-Plus at dac6573a02 (1.1.0) | - |
| ElasticTabstops | 1.5.0 | github.com/mariusv-github/ElasticTabstops at 291a9fcee6 (v1.5.0) | `patches/ElasticTabstops.patch` |
| EmojiDescription | 0.4.17 | github.com/Ruberoid/npp_emoji_description at 96229c12bb (v0.4.17) | - |
| exec++ | 0.5.0 | github.com/fernandocpaz/exec- at 265566a7e4 (v0.5.0) | - |
| Explorer | 1.9.9.0 | github.com/oviradoi/npp-explorer-plugin at ee2cfce890 (v1.9.9) | - |
| FallingBricks | 1.1.0.0 | SF npp-plugins: FallingBricks 1.1 UNI/fallingbricks_v1.1_unicode_src.zip | `patches/FallingBricks.patch` |
| FileSwitcher | 1.0.3.0 | github.com/bruderstein/FileSwitcher at 58c5e6caa0 (v1.0.3) | `patches/FileSwitcher.patch` |
| FileTools | 1.3.1.7 | GitHub dm-utils/filetools tag v1.3.1.7 | `patches/FileTools.patch` |
| FingerText2 | 26.6.15 | github.com/ultimatejimmy/FingerText2 at 16609a9cfa (26.6.15) | `patches/FingerText2.patch` |
| FixParser | 0.1.3 | github.com/chtaylo3/fix-parser at 20f4f69a4b (v0.1.3) | - |
| folderpad++ | 1.2.0 | github.com/jks-liu/folderpad-plus-plus at b055fcfb24 (its default branch) | - |
| FoldingLineHider | 1.1 | github.com/leonardchai/FoldingLineHider at 0c43f17702 (v1.1) | - |
| ForeLexer | 1.1.0 | github.com/rhyots/notepad-plus-plus-syntax-plugin-foresight-platform-fore at 6bf9da49dd (v1.1.0) | - |
| FormatSQL | 1.3.2.18 | GitHub dm-utils/formatsql v1.3.2.18 | `patches/FormatSQL.patch` |
| FWDataViz | 2.6.7.0 | github.com/shriprem/FWDataViz at b0c153d172 (v2.6.7.0) | - |
| GedcomLexer | 0.5.0.170 | SF svn .../gedcomlexer/code/trunk (r250) | `patches/GedcomLexer.patch` |
| GitHubRepoViewer | 1.1 | github.com/ufoptg/GitHubRepoViewer at 08b5664dec (its default branch) | - |
| GitSCM | 1.4.10.1 | github.com/vinsworldcom/nppGitSCM at 485652a5a9 (1.4.10.1) | `patches/GitSCM.patch` |
| GOnpp | 1.2.0.0 | github.com/tike/GOnpp at de95a6e815 (v1.2) | `patches/GOnpp.patch`, `patches/GOnpp-rt.patch` |
| GotoLineCol | 2.4.5.1 | github.com/shriprem/Goto-Line-Col-NPP-Plugin at 24aa064257 (v2.4.5.1) | - |
| HexEditor | 0.9.14.0 | github.com/chcg/NPP_HexEditor at 7ded6748bc (0.9.14) | - |
| HiddenLexers | 1.0.0 | github.com/pryrt/NppPlugin-HiddenLexers at e87185e0e3 (v1.0.0) | - |
| HLASMLexer | 1.1.1 | github.com/Zaneham/hlasm-npp at fe7541565c (v1.1.1) | `patches/HLASMLexer.patch` |
| HTMLTag | 1.6.1.0 | github.com/rdipardo/nppHTMLTag at fa122623bb (v1.6.1) | `patches/HTMLTag.patch` |
| IndentByFold | 0.7.3 | github.com/ffes/indentbyfold at dbb4c6fabc (v0.7.3) | `patches/IndentByFold.patch` |
| InputSequence | 1.5.2.0 | github.com/dasu88/NPPInputSequence at f6aa997f32 (v1.5.2) | - |
| jN | 2.2.190.21986 | github.com/sieukrem/jn-npp-plugin at 55e20d1625 (its default branch) | `patches/jN.patch`, `patches/jN-catch.patch`, `patches/jN-menus.patch` |
| JSMinNPP | 25.11.16 | github.com/sunjw/jstoolnpp at 277fdbe624 (its default branch) | - |
| JsonStringConverter | 1.0.0.0 | github.com/meysam-mahdavirad/JsonStringConverter at f46fed8cc9 (v1.0.0.0) | - |
| Language_Selector | 1.2.0.0 | github.com/hassaine-abdellah/npp-language-selector at 46fa444ce1 (v1.2) | - |
| LightExplorer | 2.0.0.0 | SF npp-plugins: LightExplorer 2.0 UNICODE/LightExplorer_2_0_src.zip | `patches/LightExplorer.patch` |
| Linter | 0.1.0.0 | github.com/deadem/notepad-pp-linter at 91a82793ce (v0.1.0.0) | `patches/Linter.patch` |
| Linter++ | 1.0.3.0 | github.com/thosrtanner/notepad-pp-linter at 4c194a73af (1.0.3) | `patches/Linter++.patch` |
| LLMAssistant | 1.2 | github.com/Gvo87/NotepadPlusPlus-LLM-Plugin at aa91c1a33d (v1.2) | - |
| LocationNavigate | 0.4.8.1 | SF git https://git.code.sf.net/p/locationnav/code (HEAD, depth 1) | `patches/LocationNavigate.patch` |
| LuaScript | 0.12 | github.com/dail8859/LuaScript at 0e8f8cf9fe (v0.12) | `patches/LuaScript.patch` |
| MarkdownTableEditor | 11.2.0 | github.com/krotname/NppMarkdownTableEditor at 986838eb1a (v11.2.0) | - |
| mimeTools | 3.2 | github.com/npp-plugins/mimetools at 7a54297972 (v3.2) | - |
| MultiClipboard | 2.1.0.0 | SF npp-plugins: MultiClipboard 2.1 unicode/..._src.zip | `patches/MultiClipboard.patch` |
| MultiReplace | 6.2.0.38 | github.com/daddel80/notepadpp-multireplace at db5065e524 (6.2.0.38) | `patches/MultiReplace.patch` |
| NativeLang | 1.1.0.0 | SF npp-plugins: NativeLang Plugin v1.2 UNI/NativeLang_1_2_src.zip | `patches/NativeLang.patch` |
| NestedDSV | 1.1.0.1 | github.com/shriprem/NestedDSV at 89608e3e00 (v1.1.0.1) | - |
| NewFileBrowser | 0.1.3 | SF locationnav Files: Source/NewFileBrowser_src_v0.1.3.zip | `patches/NewFileBrowser.patch` |
| NppAIAssistant | 0.2.0.6 | github.com/pingqLIN/NppAIAssistant at f05f90d633 (v0.2.0.6) | - |
| nppAutoDetectIndent | 2.3 | github.com/Chocobo1/nppAutoDetectIndent at 1c8af156d3 (2.3) | - |
| NppAutoIndent | 1.2.0.0 | SF npp-plugins: NppAutoIndent Plugin v1.0/NppAutoIndent_src.zip | `patches/NppAutoIndent.patch` |
| NppBplistPlugin | 3.0.0.0 | github.com/azerg/NppBplistPlugin at 5c3f8bd547 (3.0.0.0) | `patches/NppBplistPlugin.patch` |
| NppChineseConverter | 1.0.3 | github.com/lkk9898969/Npp_ChineseConverter at cef395105b (v1.0.3) | `patches/NppChineseConverter.patch` |
| NPPColorPicker | 1.0.1 | github.com/dasu88/NPPColorPicker at bf4df4d288 (v1.0.1) | - |
| nppConverter | 4.7 | github.com/npp-plugins/converter at d3837f3e0d (v4.7) | - |
| NppCrossCheck | 1.3.0.0 | github.com/pablo-code14/NppCrossCheck at 24590c59c9 (v1.3.0) | - |
| nppcrypt | 1.0.1.6 | github.com/chcg/nppcrypt at fcc9c40dda (1.0.1.6) | `patches/nppcrypt.patch` |
| NppDocShare | 0.2.0.0 | GitHub chcg/NppDocShare tag 0.2.0 | - |
| NppEditorConfig | 0.4.0 | github.com/editorconfig/editorconfig-notepad-plus-plus at 41ffff0e8e (v0.4.0) | - |
| NppEventExec | 0.9.0 | github.com/MIvanchev/NppEventExec at f63b97d56c (v0.9.0) | - |
| NppExec | 0.8.12.1 | github.com/d0vgan/nppexec at 7a5d279468 (its default branch) | - |
| NppExport | 0.4.0.0 | github.com/chcg/NPP_ExportPlugin at ff15bcd169 (0.4.0) | - |
| NppFavorites | 1.0.0.1 | github.com/heldersepu/nppfavorites at 6f92721f92 (its default branch) | - |
| NppFoldTail | 0.12.0 | github.com/seantw/NppFoldTail at 26f03b0b3c (v0.12.0) | - |
| NppFTP | 0.29.15 | github.com/ashkulz/NppFTP at 775e0600dd (v0.29.15) | `patches/NppFTP.patch` |
| NppGdiEmoji | 0.3.1.0 | github.com/seantw/NppGdiEmoji at e3bd517432 (v0.3.1) | - |
| NppImagePreview | 1.0.0 | github.com/bdgeek/NppImagePreview at 4bc01beee3 (v1.0.0) | `patches/NppImagePreview.patch` |
| NppJavaPlugin | 0.4.1 | github.com/dominikcebula/npp-java-plugin at 867e4b21ed (v0.4.1) | - |
| NPPJSONViewer | 2.2.1.0 | github.com/NPP-JSONViewer/JSON-Viewer at 905d30073b (v2.2.1.0) | - |
| NppJumpList | 1.2.2 | GitHub chcg/JumpList tag 1.2.2.10 | - |
| NppLdapFormatter | 1.0.0 | github.com/ignaciojulio/npp-ldap-formatter at 9525c7d232 (v1.0.0) | `patches/NppLdapFormatter.patch` |
| NppMarkdownFeatures | 1.0.1 | github.com/0langa/npp-markdown-features at 290c74c763 (v1.0.1) | `patches/NppMarkdownFeatures.patch` |
| NppMarkdownNext | 1.0.0 | github.com/theneet0/NppMarkdownNext at 0d41b20f48 (v1.0.0) | `patches/NppMarkdownNext.patch` |
| NppMenuScripts | 1.2.1.0 | github.com/seantw/NppMenuScripts at 7494a45f37 (v1.2.1.0) | `patches/NppMenuScripts.patch` |
| NppOpenAI | 0.5.0.0 | github.com/Krazal/nppopenai at b1adf331d4 (v0.5.0) | `patches/NppOpenAI.patch` |
| nppplugin_ofis2 | 3.0.1 | GitHub incrediblejr/nppplugins tag v3.0.1 (one repo) | `patches/nppplugin_ofis2.patch` |
| nppplugin_solutionhub | 3.0.1 | GitHub incrediblejr/nppplugins tag v3.0.1 (one repo) | `patches/nppplugin_solutionhub.patch` |
| nppplugin_solutionhub_ui | 3.0.1 | GitHub incrediblejr/nppplugins tag v3.0.1 (one repo) | `patches/nppplugin_solutionhub_ui.patch` |
| nppplugin_solutiontools | 3.0.1 | GitHub incrediblejr/nppplugins tag v3.0.1 (one repo) | `patches/nppplugin_solutiontools.patch` |
| nppplugin_svn | 3.0.1 | GitHub incrediblejr/nppplugins tag v3.0.1 (one repo) | `patches/nppplugin_svn.patch` |
| NppPluginDemo | 4.5 | github.com/npp-plugins/plugindemo at 840e368deb (v4.5) | - |
| NppPluginOpenHost | 1.1.0.0 | github.com/jejemorg/NppPluginOpenHost at 17a300ff47 (1.1) | - |
| NppPluginTemplate | 4.4 | github.com/npp-plugins/plugintemplate at ee666ff189 (v4.4) | - |
| NppPrintPreview | 1.0.1 | github.com/Denkikaiden/NppPrintPreview at b62b0faea9 (v1.0.1) | - |
| NppQCP | 2.0 | github.com/nulled666/nppqcp at 4724bca927 (2.0) | - |
| NppRestoreCursorPosition | 1.0.0 | github.com/RivieraSystems/NppRestoreCursorPosition at 4f84cf3ad4 (v1.0.0) | - |
| NppRgaIsaPlugin | 1.0.0.0 | github.com/DIMOSUS/NppRgaIsaPlugin at 2ffce47771 (v1.0.0.0) | - |
| NppS3 | 1.0.0 | github.com/bsy0318/NppS3 at 789eddb836 (v1.0.0) | - |
| NppSnippets | 1.7.1 | github.com/ffes/nppsnippets at 3386be9a71 (v1.7.1) | `patches/NppSnippets-dark.patch` |
| NppStripIpAndHost | 1.0.0 | github.com/larreblarsson/NppStripIpAndHost at 589e6f53f3 (1.0.0) | - |
| NppTags | 0.9.1 | github.com/ffes/npptags at 1d9b376054 (v0.9.1) | - |
| NppTaskList | 2.7 | github.com/Megabyteceer/npp-task-list at 795b55de64 (v2.7.0) | - |
| NppTextFX | 2.0.3 | github.com/rainman74/NPPTextFX2 at 71ec1ead27 (2.0.3) | `patches/NppTextFX.patch` |
| NppTextViz | 0.4.3 | github.com/KubaDee/NppTextViz at 200a48ef8f (its default branch) | - |
| NppTranslator | 1.0.0.0 | github.com/AndyDL24/PluginTranslateNPP at 12fdf045ae (1.0.0) | - |
| NppVim | 1.14.4.0 | github.com/h-jangra/NppVim at 90a9be011d (1.14.4.0) | `patches/NppVim.patch` |
| NppXmlTree | 1.1.0 | github.com/FalcoNefasto/npp-xml-tree at 460514bc17 (v1.1.0) | - |
| NppZenHankaku | 1.0.0 | github.com/RivieraSystems/NppZenHankaku at ca56e00034 (v1.0.0) | - |
| NWScript-Npp | 1.2.0.2300 | github.com/Leonard-The-Wise/NWScript-Npp at 9fb078f8cc (its default branch) | `patches/NWScript-Npp.patch`, `patches/NWScript-Npp-svg.patch`, `patches/NWScript-Npp-firstrun.patch` |
| NX_ASCII_Database_Helper | 3.0.0 | github.com/ZhuXuefengGitHub/NX_ASCII_Database_Helper at fa4ddf7043 (v3.0.0) | - |
| OCamlLexer | 1.0.0 | github.com/Zaneham/ocaml-npp at fc306779a3 (v1.0.0) | `patches/OCamlLexer.patch` |
| Papyrus | 1.2.2.354 | github.com/blu3mania/npp-papyrus at 888d44af0b (its default branch) | `patches/Papyrus.patch` |
| PersianKit | 1.3.1 | github.com/ahmadkhanloo/npp-persian-kit at ea0881dd6f (v1.3.1) | - |
| PipeHat | 2.5.1 | github.com/iacsha/PipeHat-npp at 6b327b38e0 (v2.5.1) | - |
| pork2sausage | 2.6 | github.com/npp-plugins/pork2sausage at 4a0c8f5ab6 (v2.6) | - |
| pycalc | 1.0.0 | github.com/pycalc-plugin/notepad-plus-plus at 3bea3ad91d (1.0.0) | `patches/pycalc.patch` |
| Python Indent | 1.0.0.5 | same hg repo as Comment Wrap | `patches/Python Indent.patch` |
| PythonScript | 3.0.27.0 | github.com/bruderstein/PythonScript at a67ca5c80c (v3.0.27) | `patches/PythonScript.patch` |
| qkNppReverseLines | 1.0.0.0 | github.com/querykuma/qkNppReverseLines at c15eb32e46 (v1.0.0.0) | - |
| QuickText | 0.2.5.1 | github.com/vinsworldcom/nppQuickText at fc21782d3b (0.2.5.1) | `patches/QuickText.patch` |
| RAScript | 0.4.1 | github.com/joshraphael/npp-rascript at fe731aed94 (v0.4.1) | `patches/RAScript.patch` |
| RegexViewer | 1.3.1.1 | GitHub dm-utils/regexviewer v1.3.1.1 | `patches/RegexViewer.patch` |
| RestApiToText | 1.4.0.1 | github.com/eljefe7000/RestApiToText at fbaf236c70 (its default branch) | - |
| rustnpp | 1.0.2 | github.com/nika-begiashvili/rustnpp at 8c2d5f3155 (its default branch) | - |
| ScrollMarks | 1.1.0 | github.com/Hong-Seungmin/ScrollMarks at 96d1e4675c (v1.1.0) | - |
| SecurePad | 2.4 | github.com/DominicTobias/SecurePad at c7b2ac94bc (v2.4) | - |
| selectNLaunch | 2.2 | github.com/npp-plugins/selectnlaunch at d124bb1840 (v2.2) | - |
| SelectQuotedText | 1.1.0 | github.com/ffes/selectquotedtext at 4425a6ced2 (v1.1.0) | - |
| SelectToClipboard | 1.0.3 | github.com/KubaDee/SelectToClipboard at d38ddc293a (v1.0.3) | - |
| SessionMgr | 1.4.4 | GitHub chcg/npp-session-manager v1.4.4 | `patches/SessionMgr.patch` |
| SimplifyJson | 1.0.1 | github.com/analystvipul/SimplifyJson at a1a4ae7682 (v1.0.1) | - |
| SpeechPlugin | 0.4.0.0 | github.com/chcg/SpeechPlugin at b0870d4ff4 (v0.4.0) | - |
| SqlColumnHighlighter | 1.0.4.0 | github.com/zhgao/npp-sql-column-highlighter at a7077bc0a5 (v1.0.4) | - |
| StayAwake_NPP | 1.5.0.0 | github.com/shriprem/StayAwake_NPP_Plugin at 14c00f2b7a (v1.5.0.0) | - |
| SurroundSelection | 1.4.1 | github.com/dail8859/SurroundSelection at dfb6805abc (v1.4.1) | - |
| TagsView | 1.0.3 | SF tagsview Files: TagsView source files/TagsView_src_03beta.zip | - |
| TCSyslogFinder | 1.1.0 | github.com/bsagarzazu/npp-tc-syslog-finder at 72618279fc (v1.1.0) | - |
| Tidy2 | 0.2 | Google Code archive source-archive.zip (npp-tidy2) | `patches/Tidy2.patch` |
| TidyText | 1.2.0.0 | github.com/gonzalu/TidyText at ab3809e132 (v1.2.0) | - |
| urlPlugin | 1.2.0.0 | github.com/SinghRajenM/nppURLPlugin at dc60f6ccce (1.2.0.0) | - |
| VirtualFolders | 1.0.4 | github.com/FatihC/VirtualFolders at e3f0d9415f (v1.0.4) | - |
| VisualStudioLineCopy | 1.0.0.2 | SF notepad-visualstudiolinecopy hg code (web tree, tip) | - |
| VSCodeKeymapNpp | 0.2.0 | github.com/14ag/vscode-to-notepadpp at 29209e4680 (v0.2.0) | - |
| WindowManager | 1.2.2.0 | SF npp-plugins: WindowManager v1.2.2/..._src.zip | `patches/WindowManager.patch` |
| XBrackets | 2.0.4 | github.com/d0vgan/npp-XBracketsLite at 76b12358e1 (its default branch) | - |
| XMLTools | 3.1.1.13 | github.com/morbac/xmltools at de7606553f (3.1.1.13) | `patches/XMLTools.patch` |
| xsvViewer | 1.0.1.0 | github.com/mgalhu/xsvViewer at 9df57722e2 (v1.0.1) | `patches/xsvViewer.patch` |
| YamlProperties | 0.5.0 | github.com/oiltea94/npp-yaml-properties at 1ce904eda8 (v0.5.0) | `patches/YamlProperties.patch` |
| YangTreeView | 1.0.0 | github.com/rogersacchelli/YangTreeView at 98029bb195 (v1.0.0) | - |
| ZenCoding-Python | 0.7.0.1 | github.com/bruderstein/ZenCoding-Python at d291792c6a (its default branch) | `patches/ZenCoding-Python.patch` |

## libraries

some plugins are built with these third-party libraries (from their own releases; most names carry the
version, the "-arm" ones are our arm32 builds of the library the plugin's own repository names):

`absl-shim`, `bitsery-5.2.4`, `boost-1.90.0`, `boost-preprocessor-1.89.0`, `boost-regex-1.89.0`, `cJSON-1.7.18`, `cmark-gfm-0.29.0.gfm.13`, `ctags-6.2.1`, `curl-gup-arm`, `editorconfig-arm`, `editorconfig-core-c-0.12.3`, `fmt-11.2.0`, `kodi-prefix-arm32`, `libplist-2.6.0`, `libssh-0.10.6`, `libyaml-0.2.5`, `loonychewy-common-ccpp`, `nlohmann-json-3.11.3`, `npp-common-ccpp`, `nppftp-3rd-arm`, `pcre2-arm32`, `pugixml-local`, `python314-arm32`, `pythonscript-lib`, `rascript-syntax-v0.1.0`, `scintilla-lexlib-3.5-local`, `spdlog-1.15.3`, `tidy-html5-5.8.0`, `wil-1.0.250325.1`, `winapi-0.2.8-arm`, `yaml-cpp-arm`.

python 3.14 for arm32 (pythonscript, pycalc) is kodi rt's build. atl and mfc for arm32 are microsoft's (visual
studio 2022 build tools 17.14), not in this repository.
