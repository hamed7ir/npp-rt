# Notepad++ RT: makes installer\Setup.cs from 7-Zip RT's Setup.cs (F:\7zip-rt\src\7zip-rt\installer\Setup.cs, its
# hardened AnyCPU WinForms installer), so both installers keep the same safety code. Every change is an exact
# replacement that must match once; the parts that differ (the look, the shell extension, "Open with" for text
# files, shortcuts, texts) are replaced as whole classes or blocks.
#   python -I npp-rt\installer\make-setup-cs.py <7-Zip RT Setup.cs> <out Setup.cs>
import os, sys

src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()


def sub(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        sys.exit('expected %d x %r, found %d' % (count, old[:80], n))
    s = s.replace(old, new)


def block(start, end, new):
    """replaces s[start marker .. end marker) (the end marker stays)"""
    global s
    i = s.index(start)
    j = s.index(end, i)
    s = s[:i] + new + s[j:]


HEADER = '''// =============================================================================
//  Notepad++ RT installer (Setup.cs) - made from 7-Zip RT's installer by npp-rt\\installer\\make-setup-cs.py
//  (7-Zip RT's came from Venetium's installer, itself from hamed7ir/DroidFinestra's AnyCPU/MSIL installer).
//
//  AnyCPU MSIL on .NET Framework 4.0 (Client Profile assemblies + System.Xml), so ONE exe runs on Windows RT 8.1
//  (its in-box .NET 4.5.1), on Windows 10 ARM32 and on x86/x64 Windows. Per user: %LocalAppData%\\Programs\\Notepad++ RT,
//  no admin. The payload is embedded as gzip resources ("payload/<file>.gz") listed with SHA-256 in payload.list.
//
//  What it sets up, all under HKEY_CURRENT_USER:
//   * the Explorer context menu "Edit with Notepad++ RT": NppShellRT.dll registered per user in
//     HKCU\\Software\\Classes - CLSID\\{6C0B1F57-3E26-4B7A-9F4E-5D2A8C7E41B3}\\InprocServer32 (Apartment) and
//     *\\shellex\\ContextMenuHandlers\\Notepad++ RT (the keys "regsvr32 NppShellRT.dll" writes too). When Explorer runs
//     elevated (UAC turned off, or the built-in Administrator account) Windows ignores per-user COM classes: then the
//     same keys go to HKLM\\Software\\Classes (Setup is elevated there too).
//   * "Open with" for text and code files: a ProgID Notepad++RT.<ext> per type, in each type's OpenWithProgids,
//     plus Capabilities under RegisteredApplications. It never takes over a default app (Notepad++ RT's own
//     Settings > Preferences > File Association does that, if the user wants it).
//   * the Start menu shortcut, the uninstall entry, HKCU\\Software\\Notepad++ RT\\Path.
//   * the look: an RT colour (Notepad++ RT's dark mode with its RT tone and matching "RT <colour>.xml" editor
//     theme) or the classic light look of upstream Notepad++. Notepad++ copies config.model.xml to config.xml on
//     its first start, so the choice goes into config.model.xml in the program folder, and into the DarkMode entry
//     of the user's %AppData%\\Notepad++ RT\\config.xml when there is one already.
//  An existing install (the uninstall entry's folder) is found and offered as an update with its current choices;
//  Notepad++ RT's update check starts Setup with --update after downloading it.
//  Uninstall removes all of it again. The user's settings and backups (%AppData%\\Notepad++ RT) stay.
//  An NppShellRT.dll that Explorer still has loaded is renamed *.rtold and removed at the next sign-in (RunOnce).
//
//  Kept from the hardened installer: verify the whole package before touching the folder, write each file as
//  .new and swap, delete only files Setup owns, refuse system/personal folders (SafeTarget), files-in-use check,
//  self-deleting uninstall.exe, close guard while installing, requirements check that never blocks installing.
//
//  Modes:
//    (no args)              install wizard (an update when Notepad++ RT is installed already)
//    --update               the same; Notepad++ RT's update check passes it
//    --check [file]         requirements report only
//    --silent [dir] [--no-menu] [--no-openwith] [--desktop] [--colour <name>]   install without UI (colour: purple,
//                           blue, teal, green, orange, red, pink, gray, classic; default: keep). exit 0 ok, 4 in use,
//                           5 bad folder, 1 error
//    --uninstall <dir> [--silent]   remove it (files, shortcuts, menu, Open with, uninstall entry)
//    (run as uninstall.exe) confirm, then uninstall its own folder
// =============================================================================
'''
i = s.index('using System;')
s = HEADER + s[i:]
sub('using System.Windows.Forms;\n', 'using System.Windows.Forms;\nusing System.Xml;\n')
sub('namespace SevenZipRtSetup', 'namespace NotepadPlusPlusRtSetup')
sub('        internal const string AppName = "7-Zip RT";\n        internal const string InstallFolderName = "7-Zip RT";\n'
    '        internal const string UninstallKey = @"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\7-Zip RT";\n'
    '        internal const string AppKey = @"Software\\7-Zip RT";\n'
    '        internal const string ShortcutDesc = "7-Zip RT - the 7-Zip file manager for ARM32 Windows";\n',
    '        internal const string AppName = "Notepad++ RT";\n        internal const string InstallFolderName = "Notepad++ RT";\n'
    '        internal const string UninstallKey = @"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Notepad++ RT";\n'
    '        internal const string AppKey = @"Software\\Notepad++ RT";\n'
    '        internal const string ShortcutDesc = "Notepad++ RT - Notepad++ for ARM32 Windows";\n')
sub('        internal const string ExeName = "7zFM.exe";\n        internal static readonly string[] ProcessNames = { "7zFM", "7zG", "7z" };',
    '        internal const string ExeName = "notepad++.exe";\n        internal static readonly string[] ProcessNames = { "notepad++", "gup" };')
sub('Its files, Start menu shortcuts, context menu, \\"Open with\\" entries and settings are removed.',
    'Its files, Start menu shortcut, context menu and \\"Open with\\" entries are removed. Your settings and backups (%AppData%\\\\Notepad++ RT) stay.')
sub('''        internal static string StartMenuFolder()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), AppName);
        }''', '''        /// <summary>The Start menu's Programs folder (the shortcut goes straight in, like upstream Notepad++'s).</summary>
        internal static string StartMenuFolder()
        {
            return Environment.GetFolderPath(Environment.SpecialFolder.Programs);
        }''')
sub('        public int Colour = -1;   // a preset of Colours; -1 = keep the colour 7zFM has saved (purple when none)',
    '        public int Colour = -1;   // a preset of Colours (Classic = the light look); -1 = keep the user\'s look')

COLOURS = '''    /// <summary>The look: the RT colours of Notepad++ RT's dark mode (Preferences > Dark Mode > RT colour; colorTone
    /// 8..15 = these presets in this order, PowerEditor\\src\\NppRtTones.h) with their editor themes ("RT <name>.xml"),
    /// or Classic, the light look of upstream Notepad++ (dark mode off). Notepad++ copies config.model.xml to config.xml
    /// on its first start: the choice goes there, and into the DarkMode entry of an existing config.xml.</summary>
    internal static class Colours
    {
        internal static readonly string[] Names = { "Purple (Kodi RT)", "Blue", "Teal", "Green", "Orange", "Red", "Pink", "Gray",
                                                    "Classic (light, like upstream Notepad++)" };
        internal static readonly int[] Rgb = { 0xa24bff, 0x3d8bff, 0x22c7b8, 0x3ccf6e, 0xff8a2b, 0xff4d5e, 0xff5fb7, 0x9aa0a6, 0x2b579a };
        // the editor background of each theme (npp-rt\\branding\\make-themes.py), for the preview
        private static readonly int[] EditorRgb = { 0x1a0b33, 0x0b1b33, 0x112d2b, 0x132b1b, 0x331d0b, 0x330b0f, 0x330b21, 0x1e1f20, 0xffffff };
        private static readonly string[] ThemeNames = { "Purple", "Blue", "Teal", "Green", "Orange", "Red", "Pink", "Gray" };
        internal const int Classic = 8;

        internal static Color ColorOf(int rgb) { return Color.FromArgb((rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255); }

        internal static string UserConfig()
        {
            return Path.Combine(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), Program.AppName), "config.xml");
        }

        /// <summary>The look of the user's config.xml: a preset, Classic (dark mode off), or -1 (no config.xml yet,
        /// or a look of their own: another tone or theme).</summary>
        internal static int Saved()
        {
            try
            {
                string p = UserConfig();
                if (!File.Exists(p)) return -1;
                var doc = new XmlDocument();
                doc.Load(p);
                var n = doc.SelectSingleNode("/NotepadPlus/GUIConfigs/GUIConfig[@name='DarkMode']") as XmlElement;
                if (n == null) return -1;
                if (!Program.Eq(n.GetAttribute("enable"), "yes")) return Classic;
                int tone;
                if (int.TryParse(n.GetAttribute("colorTone"), out tone) && tone >= 8 && tone <= 15) return tone - 8;
            }
            catch { }
            return -1;
        }

        internal static bool HasUserConfig() { try { return File.Exists(UserConfig()); } catch { return false; } }

        private static void SetDarkMode(XmlElement n, int colour)
        {
            n.SetAttribute("name", "DarkMode");
            if (colour == Classic)
            {
                n.SetAttribute("enable", "no");
                return;
            }
            n.SetAttribute("enable", "yes");
            n.SetAttribute("colorTone", (8 + colour).ToString());
            // an RT colour brings its editor theme, unless the user picked another dark theme by hand
            string cur = n.GetAttribute("darkThemeName");
            if (cur.Length == 0 || Program.Eq(cur, "DarkModeDefault.xml") || cur.StartsWith("RT ", StringComparison.OrdinalIgnoreCase))
                n.SetAttribute("darkThemeName", "RT " + ThemeNames[colour] + ".xml");
        }

        internal static string ModelXml(int colour)
        {
            string dm = colour == Classic
                ? "<GUIConfig name=\\"DarkMode\\" enable=\\"no\\" colorTone=\\"8\\" darkThemeName=\\"RT Purple.xml\\" lightThemeName=\\"\\" />"
                : "<GUIConfig name=\\"DarkMode\\" enable=\\"yes\\" colorTone=\\"" + (8 + colour) + "\\" darkThemeName=\\"RT " + ThemeNames[colour] + ".xml\\" lightThemeName=\\"\\" />";
            return "<?xml version=\\"1.0\\" encoding=\\"UTF-8\\" ?>\\r\\n<NotepadPlus>\\r\\n    <GUIConfigs>\\r\\n        " + dm +
                   "\\r\\n    </GUIConfigs>\\r\\n</NotepadPlus>\\r\\n";
        }

        /// <summary>config.model.xml in the program folder (for a first start), and the DarkMode entry of the user's
        /// config.xml when there is one (Notepad++ RT is closed while Setup runs: InUse).</summary>
        internal static void Save(string dir, int colour)
        {
            File.WriteAllText(Path.Combine(dir, "config.model.xml"), ModelXml(colour), new UTF8Encoding(false));
            string p = UserConfig();
            if (!File.Exists(p)) return;
            try
            {
                var doc = new XmlDocument();
                doc.PreserveWhitespace = true;
                doc.Load(p);
                var gcs = doc.SelectSingleNode("/NotepadPlus/GUIConfigs") as XmlElement;
                if (gcs == null) return;
                var n = gcs.SelectSingleNode("GUIConfig[@name='DarkMode']") as XmlElement;
                if (n == null) { n = doc.CreateElement("GUIConfig"); gcs.AppendChild(n); }
                SetDarkMode(n, colour);
                doc.Save(p);
            }
            catch { }
        }

        /// <summary>A preset by number (0-8) or by the first word of its name ("blue", "grey", "classic"), else -1.</summary>
        internal static int Parse(string s)
        {
            s = (s ?? "").Trim().ToLowerInvariant();
            int n;
            if (int.TryParse(s, out n)) return n >= 0 && n < Names.Length ? n : -1;
            if (s == "grey") s = "gray";
            if (s == "light") s = "classic";
            for (int i = 0; i < Names.Length; i++)
                if (Names[i].Split(' ')[0].ToLowerInvariant() == s) return i;
            return -1;
        }

        /// <summary>A small picture of the look: the editor background, the accent bar, a few lines of "text".</summary>
        internal static Bitmap Preview(int colour)
        {
            var bmp = new Bitmap(64, 48);
            using (var g = Graphics.FromImage(bmp))
            {
                bool light = colour == Classic;
                g.Clear(ColorOf(EditorRgb[colour]));
                using (var a = new SolidBrush(ColorOf(Rgb[colour]))) g.FillRectangle(a, 0, 0, 64, 6);
                using (var m = new SolidBrush(light ? Color.FromArgb(0xe4, 0xe4, 0xe4) : Color.FromArgb(40, 255, 255, 255))) g.FillRectangle(m, 0, 6, 10, 42);
                int[] widths = { 40, 28, 46, 22, 34 };
                for (int i = 0; i < widths.Length; i++)
                    using (var t = new SolidBrush(i % 2 == 0 ? (light ? Color.FromArgb(0x00, 0x00, 0x80) : ColorOf(Rgb[colour]))
                                                             : (light ? Color.FromArgb(0x40, 0x40, 0x40) : Color.FromArgb(0xdc, 0xdc, 0xcc))))
                        g.FillRectangle(t, 14, 11 + i * 7, widths[i], 3);
                using (var p = new Pen(Color.FromArgb(0x4a, 0x13, 0x88))) g.DrawRectangle(p, 0, 0, 63, 47);
            }
            return bmp;
        }
    }

'''
block('    /// <summary>The accent colours: the presets of 7zFM', '    /// <summary>Elevated processes:', COLOURS)
# the icons of the look (NppRT-icons.dll): Setup-icons.cs.in, with the type table of npp-rt\branding\filetypes.py
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'branding'))
import filetypes
_exts = [e for _, _, es in filetypes.TYPES for e in es.split()]
ICONS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Setup-icons.cs.in'), encoding='utf-8').read()
ICONS = ICONS.replace('/*TYPEICONS*/', ' '.join('%s:%d' % (e, n) for n, _, es in filetypes.TYPES for e in es.split()))
sub('        /// <summary>A small picture of the look: the editor background', ICONS + '        /// <summary>A small picture of the look: the editor background')
sub('                return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "7-Zip RT File Manager.lnk");',
    '                return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), Program.AppName + ".lnk");', 0) \
    if False else None
sub('            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "7-Zip RT File Manager.lnk");',
    '            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), Program.AppName + ".lnk");')
sub('/// <summary>The 7-Zip RT this user has installed already', '/// <summary>The Notepad++ RT this user has installed already')
sub('Fix = "Use the 7-Zip RT package for this PC\'s processor."', 'Fix = "Use the Notepad++ RT Setup for this PC\'s processor."')
sub('            foreach (var name in new[] { Program.ExeName, "7zG.exe", "7z.exe" })',
    '            foreach (var name in new[] { Program.ExeName, @"updater\\gup.exe" })')
# the shell extension
sub('    // ── the Explorer context menu: the same per-user keys as RegistryContextMenu.cpp',
    '    // ── the Explorer context menu: NppShellRT.dll, the same keys as its DllRegisterServer')
sub('        internal const string Clsid = "{C42164BB-87D7-44A4-A8F0-9F04F09F4142}";\n        private const string Name = "7-Zip RT Shell Extension";\n        private const string Handler = "7-Zip RT";',
    '        internal const string Clsid = "{6C0B1F57-3E26-4B7A-9F4E-5D2A8C7E41B3}";\n        private const string Name = "Notepad++ RT Shell Extension";\n        private const string Handler = "Notepad++ RT";')
sub('        private static readonly string[] MenuClasses = { "*", "Folder", "Directory" };\n        private static readonly string[] DragDropClasses = { "Directory", "Drive" };',
    '        private static readonly string[] MenuClasses = { "*" };            // files (Notepad++ edits files)\n        private static readonly string[] DragDropClasses = { };')
sub('''        /// account - never uses per-user COM classes, so there the same keys go to HKLM; Setup started from that
        /// Explorer is elevated too, so it can write them. (7zFM's option and regsvr32 do the same,
        /// RegistryContextMenu.cpp RegistrationRoot.)</summary>''', '''        /// account - never uses per-user COM classes, so there the same keys go to HKLM; Setup started from that
        /// Explorer is elevated too, so it can write them. (regsvr32 NppShellRT.dll does the same.)</summary>''')
sub('        /// <summary>The 7-zip.dll the registration points at', '        /// <summary>The NppShellRT.dll the registration points at')
sub("        /// Explorer's uninstall has; only 7-Zip RT's own keys there", "        /// Explorer's uninstall has; only Notepad++ RT's own keys there")

FILEASSOC = '''    // ── "Open with": a ProgID Notepad++RT.<ext> per text/code type, never the default app ─────────────────────────
    internal static class FileAssoc
    {
        private const string Prefix = "Notepad++RT.";
        private const string NppProgId = "Notepad++RT_file";   // Notepad++ RT's own Preferences > File Association
        private const string Classes = @"Software\\Classes\\";
        private const string CapKey = Program.AppKey + @"\\Capabilities";
        private const string RegAppsKey = @"Software\\RegisteredApplications";
        private const string Exts = "txt log ini inf cfg conf config properties toml xml xsd xsl xslt json jsonc yml yaml md markdown " +
            "csv tsv nfo diz reg bat cmd ps1 psm1 psd1 sh bash c cc cpp cxx h hh hpp hxx inl cs vb vbs java kt kts js mjs cjs ts tsx jsx " +
            "py pyw rb pl pm php lua go rs swift sql html htm xhtml css scss less asm s mak cmake gradle patch diff tex rc def " +
            "iss nsi nsh srt vtt manifest xaml csproj vcxproj vbproj sln props targets filters gitignore gitattributes editorconfig";

        [DllImport("shell32.dll")] private static extern void SHChangeNotify(int eventId, int flags, IntPtr item1, IntPtr item2);
        private const int SHCNE_ASSOCCHANGED = 0x08000000;

        internal static string[] Types() { return Exts.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries); }

        /// <summary>iconColour: the look whose icons the types get (Colours: NppRT-icons.dll).</summary>
        internal static void Register(string dir, int iconColour)
        {
            string exe = Path.Combine(dir, Program.ExeName);
            using (var cap = Registry.CurrentUser.CreateSubKey(CapKey))
            {
                cap.SetValue("ApplicationName", Program.AppName);
                cap.SetValue("ApplicationDescription", "Notepad++ RT, Notepad++ for ARM32 Windows (unofficial port of Notepad++ by Don Ho)");
                cap.SetValue("ApplicationIcon", Colours.IconValue(dir, iconColour, Colours.AppIcon, false));
                using (var fa = cap.CreateSubKey("FileAssociations"))
                    foreach (var t in Types()) fa.SetValue("." + t, Prefix + t);
            }
            using (var ra = Registry.CurrentUser.CreateSubKey(RegAppsKey)) ra.SetValue(Program.AppName, CapKey);
            foreach (var t in Types())
            {
                using (var k = Registry.CurrentUser.CreateSubKey(Classes + Prefix + t))
                {
                    k.SetValue("", t.ToUpperInvariant() + " file");
                    using (var i = k.CreateSubKey("DefaultIcon")) i.SetValue("", Colours.IconValue(dir, iconColour, Colours.TypeIcon(t), true));
                    using (var o = k.CreateSubKey(@"shell\\open")) o.SetValue("FriendlyAppName", Program.AppName);
                    using (var c = k.CreateSubKey(@"shell\\open\\command")) c.SetValue("", "\\"" + exe + "\\" \\"%1\\"");
                }
                using (var ow = Registry.CurrentUser.CreateSubKey(Classes + "." + t + @"\\OpenWithProgids"))
                    ow.SetValue(Prefix + t, new byte[0], RegistryValueKind.None);
            }
            SHChangeNotify(SHCNE_ASSOCCHANGED, 0, IntPtr.Zero, IntPtr.Zero);
        }

        /// <summary>The notepad++.exe the Notepad++RT.txt ProgID opens, or null.</summary>
        internal static string RegisteredExe()
        {
            string cmd = Reg.Default(Classes + Prefix + @"txt\\shell\\open\\command");
            if (string.IsNullOrEmpty(cmd) || cmd[0] != '"') return null;
            int end = cmd.IndexOf('"', 1);
            return end > 1 ? cmd.Substring(1, end - 1) : null;
        }

        /// <summary>Removes every Notepad++RT.* ProgID, its OpenWithProgids values, a default set to one of them, and
        /// Notepad++ RT's own Notepad++RT_file associations (made in its Preferences) when they point into dir.</summary>
        internal static void Unregister(string dir)
        {
            var progIds = new List<string>();
            var exts = new List<string>();
            bool ownFile = Uninstaller.Inside(ExeOf(Reg.Default(Classes + NppProgId + @"\\shell\\open\\command")), dir);
            try
            {
                using (var cls = Registry.CurrentUser.OpenSubKey(@"Software\\Classes"))
                    if (cls != null)
                        foreach (var n in cls.GetSubKeyNames())
                        {
                            if (n.StartsWith(Prefix, StringComparison.OrdinalIgnoreCase)) progIds.Add(n);
                            else if (n.StartsWith(".")) exts.Add(n);
                        }
            }
            catch { }
            foreach (var ext in exts)
            {
                try
                {
                    string key = Classes + ext;
                    using (var ow = Registry.CurrentUser.OpenSubKey(key + @"\\OpenWithProgids", true))
                        if (ow != null)
                            foreach (var v in ow.GetValueNames())
                                if (v.StartsWith(Prefix, StringComparison.OrdinalIgnoreCase) || (ownFile && Program.Eq(v, NppProgId))) ow.DeleteValue(v, false);
                    Reg.DeleteIfEmpty(key + @"\\OpenWithProgids");
                    string def = Reg.Default(key);
                    if (def != null && (def.StartsWith(Prefix, StringComparison.OrdinalIgnoreCase) || (ownFile && Program.Eq(def, NppProgId))))
                        using (var k = Registry.CurrentUser.OpenSubKey(key, true)) if (k != null) k.DeleteValue("", false);
                    Reg.DeleteIfEmpty(key);
                }
                catch { }
            }
            foreach (var p in progIds)
                try { Registry.CurrentUser.DeleteSubKeyTree(Classes + p, false); } catch { }
            if (ownFile)
                foreach (var p in new[] { NppProgId, "Notepad++RT_backup" })
                    try { Registry.CurrentUser.DeleteSubKeyTree(Classes + p, false); } catch { }
            try { using (var ra = Registry.CurrentUser.OpenSubKey(RegAppsKey, true)) if (ra != null) ra.DeleteValue(Program.AppName, false); } catch { }
            Reg.DeleteIfEmpty(RegAppsKey);
            try { Registry.CurrentUser.DeleteSubKeyTree(CapKey, false); } catch { }
            SHChangeNotify(SHCNE_ASSOCCHANGED, 0, IntPtr.Zero, IntPtr.Zero);
        }

        private static string ExeOf(string cmd)
        {
            if (string.IsNullOrEmpty(cmd) || cmd[0] != '"') return null;
            int end = cmd.IndexOf('"', 1);
            return end > 1 ? cmd.Substring(1, end - 1) : null;
        }
    }

'''
block('    // ── "Open with": a ProgID 7-ZipRT.<ext>', '    // ── files Explorer still has loaded', FILEASSOC)
# every type Setup offers has an icon of its own or the generic one (filetypes.py)
_missing = [e for e in FILEASSOC.split('private const string Exts = ', 1)[1].split(';', 1)[0].replace('"', ' ').replace('+', ' ').split()
            if e not in _exts]
if _missing:
    sys.exit('filetypes.py has no icon for: %s' % ' '.join(_missing))
sub('    // ── files Explorer still has loaded (7-zip.dll):', '    // ── files Explorer still has loaded (NppShellRT.dll):')
sub('        private const string ValueName = "7-Zip RT clean-up";', '        private const string ValueName = "Notepad++ RT clean-up";')
sub('            // PASS 2 - each file as <name>.new, verified, then swapped in. A file Explorer has loaded (7-zip.dll on an',
    '            // PASS 2 - each file as <name>.new, verified, then swapped in. A file Explorer has loaded (NppShellRT.dll on an')
INSTALL_TAIL = '''            string exe = Path.Combine(targetDir, Program.ExeName);
            string uninst = Path.Combine(targetDir, "uninstall.exe");

            // the look: the one chosen; else the user's own stays (a first start gets the package's config.model.xml)
            if (opt.Colour >= 0) Colours.Save(targetDir, opt.Colour);
            // the icons in the look's colour (Classic: the original ones); keeping the look keeps their colour
            int icons = opt.Colour >= 0 ? opt.Colour : Colours.SavedIconColour();
            if (icons < 0) icons = Math.Max(0, Colours.Saved());
            Colours.SaveIconColour(icons);
            string iconPath;
            int iconIndex;
            Colours.AppIconLocation(targetDir, icons, out iconPath, out iconIndex);

            Report(progress, "Creating shortcuts...");
            File.Copy(Application.ExecutablePath, uninst, true);
            Shortcut.Create(Path.Combine(Program.StartMenuFolder(), Program.AppName + ".lnk"), exe, null, targetDir, iconPath, iconIndex, Program.ShortcutDesc);
            string desktopLnk = Existing.DesktopLink();
            if (opt.Desktop) Shortcut.Create(desktopLnk, exe, null, targetDir, iconPath, iconIndex, Program.ShortcutDesc);
            else Uninstaller.RemoveShortcutIfOurs(desktopLnk, targetDir);   // an update without the desktop shortcut

            Report(progress, "Registering...");
            using (var k = Registry.CurrentUser.CreateSubKey(Program.AppKey)) k.SetValue("Path", targetDir + "\\\\");
            string dll = Path.Combine(targetDir, "NppShellRT.dll");
            if (opt.Menu && File.Exists(dll)) ShellExt.Register(dll);
            else if (Uninstaller.Inside(ShellExt.RegisteredDll(), targetDir)) ShellExt.Unregister();
            if (opt.OpenWith) FileAssoc.Register(targetDir, icons);
            else if (Uninstaller.Inside(FileAssoc.RegisteredExe(), targetDir)) FileAssoc.Unregister(targetDir);
            RegisterUninstall(targetDir, Colours.IconValue(targetDir, icons, Colours.AppIcon, false), uninst);
            Report(progress, "Done.");
'''
block('            string fm = Path.Combine(targetDir, Program.ExeName);', '        }\n\n        private static void RegisterUninstall', INSTALL_TAIL)
sub('                    k.SetValue("Comments", "unofficial fork of 7-Zip by Igor Pavlov; " + Info.Flavor + " package");\n'
    '                    k.SetValue("URLInfoAbout", "https://github.com/hamed7ir/7zip-rt");',
    '                    k.SetValue("Comments", "unofficial ARM32 port of Notepad++ by Don Ho; " + Info.Flavor + " package");\n'
    '                    k.SetValue("URLInfoAbout", "https://github.com/hamed7ir/npp-rt");')
sub('''            // only what points INTO this folder: another copy of 7-Zip RT may own the same names
            string menu = Program.StartMenuFolder();
            RemoveShortcutIfOurs(Path.Combine(menu, "7-Zip RT File Manager.lnk"), dir);
            RemoveShortcutIfOurs(Path.Combine(menu, "7-Zip RT Help.lnk"), dir);
            try { Directory.Delete(menu, false); } catch { }   // only if empty now
            RemoveShortcutIfOurs(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "7-Zip RT File Manager.lnk"), dir);
            if (Inside(ShellExt.RegisteredDll(), dir)) ShellExt.Unregister();
            if (Inside(FileAssoc.RegisteredExe(), dir) || FileAssoc.RegisteredExe() == null) FileAssoc.Unregister();''',
    '''            // only what points INTO this folder: another copy of Notepad++ RT may own the same names
            RemoveShortcutIfOurs(Path.Combine(Program.StartMenuFolder(), Program.AppName + ".lnk"), dir);
            RemoveShortcutIfOurs(Existing.DesktopLink(), dir);
            if (Inside(ShellExt.RegisteredDll(), dir)) ShellExt.Unregister();
            if (Inside(FileAssoc.RegisteredExe(), dir) || FileAssoc.RegisteredExe() == null) FileAssoc.Unregister(dir);''')
sub("                try { Registry.CurrentUser.DeleteSubKeyTree(Program.AppKey, false); } catch { }   // 7-Zip RT's settings",
    "                try { Registry.CurrentUser.DeleteSubKeyTree(Program.AppKey, false); } catch { }   // Path, the update check's values")
sub('        /// <summary>iconIndex: an icon\'s index in iconPath, or minus its resource id (7zRT-icons.dll\'s ids).</summary>',
    '        /// <summary>iconIndex: an icon\'s index in iconPath, or minus its resource id.</summary>')

# the wizard
sub('    /// <summary>The install wizard, dark with Kodi RT purple like the program.', '    /// <summary>The install wizard, dark with Kodi RT purple like the RT look.')
sub('''        private readonly Image _logo;      // the program icon, 48 px, purple: the preview shows it in the colour
        private readonly int _customRgb;   // a saved colour that is not a preset (an item "keep my colour"), or -1
''', '''        private readonly Image _logo;      // the program icon, 48 px: the preview shows it in the look's colour
        private readonly PictureBox _icon;
        private readonly bool _keepItem;   // the last item is "keep my current look"
''')
sub('''            // an update: 7-Zip RT is installed already (the uninstall entry's folder) - keep its folder and choices
            string existing = Existing.Dir();
            string oldVersion = existing != null ? Existing.Version() : null;
            int savedRgb = Colours.SavedRgb();
            _customRgb = savedRgb >= 0 && Array.IndexOf(Colours.Rgb, savedRgb) < 0 ? savedRgb : -1;
''', '''            // an update: Notepad++ RT is installed already (the uninstall entry's folder) - keep its folder and choices
            string existing = Existing.Dir();
            string oldVersion = existing != null ? Existing.Version() : null;
            int saved = Colours.Saved();
            _keepItem = saved < 0 && Colours.HasUserConfig();
''')
sub('                : "unofficial fork of 7-Zip by Igor Pavlov - per user, no admin needed";',
    '                : "unofficial ARM32 port of Notepad++ by Don Ho - per user, no admin needed";')
sub('            _menu = new CheckBox { Left = 18, Top = 152, Width = 524, Text = "Add 7-Zip RT to the Explorer context menu", Checked = menuOn };\n'
    '            _openWith = new CheckBox { Left = 18, Top = 176, Width = 524, Text = "Add 7-Zip RT to \\"Open with\\" for archives (your default apps stay)", Checked = openWithOn };',
    '            _menu = new CheckBox { Left = 18, Top = 152, Width = 524, Text = "Add \\"Edit with Notepad++ RT\\" to the Explorer context menu", Checked = menuOn };\n'
    '            _openWith = new CheckBox { Left = 18, Top = 176, Width = 524, Text = "Add Notepad++ RT to \\"Open with\\" for text and code files (your default apps stay)", Checked = openWithOn };')
sub('''            // the colour: 7zFM's theme accent, and the program and archive icons in it
            var cl = new Label { Left = 18, Top = 238, Width = 60, Height = 18, Text = "Colour:" };''', '''            // the look: an RT colour (dark) or the classic light look
            var cl = new Label { Left = 18, Top = 238, Width = 60, Height = 18, Text = "Look:" };''')
sub('''            _colour = new ComboBox { Left = 80, Top = 234, Width = 210,''', '''            _colour = new ComboBox { Left = 80, Top = 234, Width = 210,''')
sub('''            if (_customRgb >= 0) _colour.Items.Add(string.Format("Keep my colour (#{0:x6})", _customRgb));
            _colour.SelectedIndex = _customRgb >= 0 ? Colours.Names.Length : (savedRgb >= 0 ? Array.IndexOf(Colours.Rgb, savedRgb) : 0);''',
    '''            if (_keepItem) _colour.Items.Add("Keep my current look");
            _colour.SelectedIndex = _keepItem ? Colours.Names.Length : (saved >= 0 ? saved : 0);''')
sub('''            _preview = new PictureBox { Left = 306, Top = 222, Width = 48, Height = 48, SizeMode = PictureBoxSizeMode.CenterImage };
            var cn = new Label { Left = 362, Top = 222, Width = 182, Height = 54, ForeColor = Dim, Text = "for the theme, the program icon and the archive icons (Options can change it later)" };''',
    '''            _preview = new PictureBox { Left = 300, Top = 222, Width = 64, Height = 48, SizeMode = PictureBoxSizeMode.CenterImage };
            _icon = new PictureBox { Left = 370, Top = 222, Width = 48, Height = 48, SizeMode = PictureBoxSizeMode.CenterImage };
            var cn = new Label { Left = 426, Top = 222, Width = 118, Height = 54, ForeColor = Dim, Text = "theme and icons (Preferences > Dark Mode can change it)" };''')
sub('''        /// <summary>The preset an item stands for (the "keep my colour" item: the preset 7zFM uses for it).</summary>
        private int PresetOfItem(int item)
        {
            return item >= 0 && item < Colours.Names.Length ? item : Colours.Nearest(_customRgb);
        }''', '''        /// <summary>The preset an item stands for (the "keep my current look" item: -1).</summary>
        private int PresetOfItem(int item)
        {
            return item >= 0 && item < Colours.Names.Length ? item : -1;
        }''')
sub('            int rgb = e.Index < Colours.Rgb.Length ? Colours.Rgb[e.Index] : _customRgb;',
    '            int rgb = e.Index < Colours.Rgb.Length ? Colours.Rgb[e.Index] : 0x808080;')
sub('''            if (_logo == null) return;
            var old = _preview.Image;
            _preview.Image = Colours.Tint(_logo, PresetOfItem(_colour.SelectedIndex));''', '''            var old = _preview.Image;
            int p = PresetOfItem(_colour.SelectedIndex);
            _preview.Image = p >= 0 ? Colours.Preview(p) : null;
            var oldIcon = _icon.Image;
            int ic = p >= 0 ? p : Colours.SavedIconColour();
            _icon.Image = _logo != null && ic >= 0 ? Colours.Tint(_logo, ic) : null;
            if (oldIcon != null) oldIcon.Dispose();''')
sub('            if (MessageBox.Show(this, Program.AppName + " was installed.\\n\\nOpen the 7-Zip RT File Manager now?", "Setup",',
    '            if (MessageBox.Show(this, Program.AppName + " was installed.\\n\\nOpen Notepad++ RT now?", "Setup",')
sub('    // ── files in use: 7-Zip RT programs running from the install folder',
    '    // ── files in use: Notepad++ RT programs running from the install folder')
sub('''        /// <summary>Null when no 7-Zip RT program runs from <paramref name="dir"/>, else a sentence saying one does.
        /// They are the user's to close; nothing is ever killed. (Explorer holding 7-zip.dll is fine: Setup renames''',
    '''        /// <summary>Null when no Notepad++ RT program runs from <paramref name="dir"/>, else a sentence saying one does.
        /// They are the user's to close; nothing is ever killed. (Explorer holding NppShellRT.dll is fine: Setup renames''')
# the preview tints the original icon (setup.logo.ico); setup.icon.ico, the window's icon, is the purple one
sub('            try { using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("setup.icon.ico")) if (s != null) _logo = new Icon(s, 48, 48).ToBitmap(); } catch { }',
    '            try { using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("setup.logo.ico")) if (s != null) _logo = new Icon(s, 48, 48).ToBitmap(); } catch { }')
sub('            Controls.Add(cl); Controls.Add(_colour); Controls.Add(_preview); Controls.Add(cn);',
    '            Controls.Add(cl); Controls.Add(_colour); Controls.Add(_preview); Controls.Add(_icon); Controls.Add(cn);')
body = s[s.index('using System;'):]
left = [w for w in ('7-Zip', '7zFM', '7zG', '7zRT', 'Igor', 'SevenZip', '7-zip.dll') if w in body]
if left:
    lines = [l.strip() for l in body.splitlines() if any(w in l for w in left)]
    sys.exit('7-Zip leftovers: %s\n%s' % (left, '\n'.join(lines[:20])))
open(out, 'w', encoding='utf-8', newline='\r\n').write(s)
print('Setup.cs written: %d lines' % s.count('\n'))
