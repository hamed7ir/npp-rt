// =============================================================================
//  Notepad++ RT installer (Setup.cs) - made from 7-Zip RT's installer by npp-rt\installer\make-setup-cs.py
//  (7-Zip RT's came from Venetium's installer, itself from hamed7ir/DroidFinestra's AnyCPU/MSIL installer).
//
//  AnyCPU MSIL on .NET Framework 4.0 (Client Profile assemblies + System.Xml), so ONE exe runs on Windows RT 8.1
//  (its in-box .NET 4.5.1), on Windows 10 ARM32 and on x86/x64 Windows. Per user: %LocalAppData%\Programs\Notepad++ RT,
//  no admin. The payload is embedded as gzip resources ("payload/<file>.gz") listed with SHA-256 in payload.list.
//
//  What it sets up, all under HKEY_CURRENT_USER:
//   * the Explorer context menu "Edit with Notepad++ RT": NppShellRT.dll registered per user in
//     HKCU\Software\Classes - CLSID\{6C0B1F57-3E26-4B7A-9F4E-5D2A8C7E41B3}\InprocServer32 (Apartment) and
//     *\shellex\ContextMenuHandlers\Notepad++ RT (the keys "regsvr32 NppShellRT.dll" writes too). When Explorer runs
//     elevated (UAC turned off, or the built-in Administrator account) Windows ignores per-user COM classes: then the
//     same keys go to HKLM\Software\Classes (Setup is elevated there too).
//   * "Open with" for text and code files: a ProgID Notepad++RT.<ext> per type, in each type's OpenWithProgids,
//     plus Capabilities under RegisteredApplications. It never takes over a default app (Notepad++ RT's own
//     Settings > Preferences > File Association does that, if the user wants it).
//   * the Start menu shortcut, the uninstall entry, HKCU\Software\Notepad++ RT\Path.
//   * the look: an RT colour (Notepad++ RT's dark mode with its RT tone and matching "RT <colour>.xml" editor
//     theme) or the classic light look of upstream Notepad++. Notepad++ copies config.model.xml to config.xml on
//     its first start, so the choice goes into config.model.xml in the program folder, and into the DarkMode entry
//     of the user's %AppData%\Notepad++ RT\config.xml when there is one already.
//  An existing install (the uninstall entry's folder) is found and offered as an update with its current choices;
//  Notepad++ RT's update check starts Setup with --update after downloading it.
//  Uninstall removes all of it again. The user's settings and backups (%AppData%\Notepad++ RT) stay.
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
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using System.Xml;
using Microsoft.Win32;

namespace NotepadPlusPlusRtSetup
{
    internal static class Program
    {
        internal const string AppName = "Notepad++ RT";
        internal const string InstallFolderName = "Notepad++ RT";
        internal const string UninstallKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Notepad++ RT";
        internal const string AppKey = @"Software\Notepad++ RT";
        internal const string ShortcutDesc = "Notepad++ RT - Notepad++ for ARM32 Windows";
        internal const string Publisher = "Hamed Ghorbani";
        internal const string ExeName = "notepad++.exe";
        internal static readonly string[] ProcessNames = { "notepad++", "gup" };   // Process.GetProcessesByName

        [STAThread]
        private static int Main(string[] args)
        {
            bool quiet = Array.Exists(args, a => Eq(a, "--silent"));
            try
            {
                string a0 = args.Length >= 1 ? args[0] : "";
                if (Eq(a0, "--uninstall"))
                {
                    string dir = args.Length >= 2 && !args[1].StartsWith("--") ? args[1].Trim().Trim('"') : Path.GetDirectoryName(Application.ExecutablePath);
                    if (quiet)
                    {
                        if (InUse.Check(dir) != null) return 4;
                        if (!SafeTarget.IsInstalledCopy(dir)) return 5;
                        return Uninstaller.Run(dir) ? 0 : 1;
                    }
                    Application.EnableVisualStyles();
                    Application.SetCompatibleTextRenderingDefault(false);
                    return UninstallWithUi(dir, false);
                }
                if (Eq(a0, "--check"))
                {
                    var rep = Requirements.Check(null);
                    string text = Requirements.Format(rep);
                    if (args.Length >= 2) File.WriteAllText(args[1], text, Encoding.UTF8);
                    else MessageBox.Show(text, AppName + " " + Info.AppVersion + " (" + Info.Flavor + ") - requirements");
                    return Requirements.ExitCode(rep);
                }
                if (Eq(a0, "--silent"))
                {
                    string dir = DefaultDir();
                    var opt = new Options { Menu = true, OpenWith = true, Desktop = false, Colour = -1 };
                    for (int i = 1; i < args.Length; i++)
                    {
                        if (Eq(args[i], "--no-menu")) opt.Menu = false;
                        else if (Eq(args[i], "--no-openwith")) opt.OpenWith = false;
                        else if (Eq(args[i], "--desktop")) opt.Desktop = true;
                        else if ((Eq(args[i], "--colour") || Eq(args[i], "--color")) && i + 1 < args.Length)
                        {
                            opt.Colour = Colours.Parse(args[++i]);
                            if (opt.Colour < 0) return 2;
                        }
                        else if (args[i].StartsWith("-") || args[i].StartsWith("/")) return 2;
                        else dir = args[i];
                    }
                    if (SafeTarget.Problem(dir) != null) return 5;
                    if (InUse.Check(dir) != null) return 4;
                    Installer.Install(dir, opt, null);
                    return 0;
                }

                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                if (Eq(Path.GetFileNameWithoutExtension(Application.ExecutablePath), "uninstall"))
                    return UninstallWithUi(Path.GetDirectoryName(Application.ExecutablePath), true);
                if (a0.Length > 0 && !Eq(a0, "--update")) return 2;
                Application.Run(new InstallForm());
                return 0;
            }
            catch (Exception ex)
            {
                if (quiet) { try { Console.Error.WriteLine(ex.ToString()); } catch { } return 1; }
                try { MessageBox.Show(ex.ToString(), AppName + " Setup - error", MessageBoxButtons.OK, MessageBoxIcon.Error); } catch { }
                return 1;
            }
        }

        private static int UninstallWithUi(string dir, bool confirm)
        {
            if (confirm && MessageBox.Show("Remove " + AppName + " from this computer?\n\nIts files, Start menu shortcut, context menu and \"Open with\" entries are removed. Your settings and backups (%AppData%\\Notepad++ RT) stay.",
                    "Uninstall " + AppName, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return 0;
            string busy;
            while ((busy = InUse.Check(dir)) != null)
                if (MessageBox.Show(busy + "\n\nClose all its windows, then press Retry.", "Uninstall " + AppName,
                    MessageBoxButtons.RetryCancel, MessageBoxIcon.Warning) != DialogResult.Retry) return 4;
            if (!SafeTarget.IsInstalledCopy(dir))
            {
                MessageBox.Show(dir + "\n\ndoesn't look like an installed " + AppName + " (no " + ExeName + " and uninstall.exe in it), so nothing was removed.",
                    "Uninstall " + AppName, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return 5;
            }
            Uninstaller.Run(dir);
            return 0;
        }

        internal static bool Eq(string a, string b) { return string.Equals(a, b, StringComparison.OrdinalIgnoreCase); }

        internal static string DefaultDir()
        {
            string p = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            return Path.Combine(Path.Combine(p, "Programs"), InstallFolderName);
        }

        /// <summary>The Start menu's Programs folder (the shortcut goes straight in, like upstream Notepad++'s).</summary>
        internal static string StartMenuFolder()
        {
            return Environment.GetFolderPath(Environment.SpecialFolder.Programs);
        }
    }

    internal sealed class Options
    {
        public bool Menu, OpenWith, Desktop;
        public int Colour = -1;   // a preset of Colours (Classic = the light look); -1 = keep the user's look
    }

    /// <summary>The look: the RT colours of Notepad++ RT's dark mode (Preferences > Dark Mode > RT colour; colorTone
    /// 8..15 = these presets in this order, PowerEditor\src\NppRtTones.h) with their editor themes ("RT <name>.xml"),
    /// or Classic, the light look of upstream Notepad++ (dark mode off). Notepad++ copies config.model.xml to config.xml
    /// on its first start: the choice goes there, and into the DarkMode entry of an existing config.xml.</summary>
    internal static class Colours
    {
        internal static readonly string[] Names = { "Purple (Kodi RT)", "Blue", "Teal", "Green", "Orange", "Red", "Pink", "Gray",
                                                    "Classic (light, like upstream Notepad++)" };
        internal static readonly int[] Rgb = { 0xa24bff, 0x3d8bff, 0x22c7b8, 0x3ccf6e, 0xff8a2b, 0xff4d5e, 0xff5fb7, 0x9aa0a6, 0x2b579a };
        // the editor background of each theme (npp-rt\branding\make-themes.py), for the preview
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
                ? "<GUIConfig name=\"DarkMode\" enable=\"no\" colorTone=\"8\" darkThemeName=\"RT Purple.xml\" lightThemeName=\"\" />"
                : "<GUIConfig name=\"DarkMode\" enable=\"yes\" colorTone=\"" + (8 + colour) + "\" darkThemeName=\"RT " + ThemeNames[colour] + ".xml\" lightThemeName=\"\" />";
            return "<?xml version=\"1.0\" encoding=\"UTF-8\" ?>\r\n<NotepadPlus>\r\n    <GUIConfigs>\r\n        " + dm +
                   "\r\n    </GUIConfigs>\r\n</NotepadPlus>\r\n";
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

        // ── the icons: NppRT-icons.dll next to notepad++.exe (npp-rt\branding\make-icon-sets.py) has the program icon
        // and the file type icons in every look: colour c (these presets, Classic = 8, the original) has the program
        // icon at resource id (c + 1) * 100 + 99 and file type icon n at (c + 1) * 100 + n (npp-rt\branding\filetypes.py).
        // Setup points the shortcuts, the "Open with" types and the uninstall entry at the look's icons; Notepad++ RT
        // does it again when its RT colour changes (NppRtIcons.cpp); NppShellRT.dll reads IconColour for its menu icon.
        internal const string IconsDll = "NppRT-icons.dll";
        internal const int AppIcon = 99, GenericIcon = 50;
        private const string TypeIcons = "txt:1 nfo:1 diz:1 srt:1 vtt:1 log:2 ini:3 inf:3 cfg:3 conf:3 config:3 properties:3 toml:3 editorconfig:3 gitignore:3 gitattributes:3 reg:4 xml:5 xsd:5 xsl:5 xslt:5 xaml:5 manifest:5 csproj:5 vcxproj:5 vbproj:5 props:5 targets:5 filters:5 json:6 jsonc:6 yml:7 yaml:7 md:8 markdown:8 csv:9 tsv:9 html:10 htm:10 xhtml:10 css:11 scss:11 less:11 js:12 mjs:12 cjs:12 jsx:12 ts:13 tsx:13 py:14 pyw:14 c:15 cc:16 cpp:16 cxx:16 inl:16 h:17 hh:17 hpp:17 hxx:17 cs:18 java:19 kt:20 kts:20 vb:21 vbs:21 sh:22 bash:22 bat:23 cmd:23 ps1:24 psm1:24 psd1:24 sql:25 php:26 rb:27 pl:28 pm:28 lua:29 go:30 rs:31 swift:32 asm:33 s:33 mak:34 cmake:34 gradle:34 patch:35 diff:35 tex:36 rc:37 def:37 iss:38 nsi:39 nsh:39 sln:40";   // ext:n ... (made from filetypes.py)

        internal static int IconId(int colour, int n) { return (colour + 1) * 100 + n; }

        /// <summary>The file type icon of an extension (without the dot), GenericIcon when it has none of its own.</summary>
        internal static int TypeIcon(string ext)
        {
            string key = " " + ext.ToLowerInvariant() + ":";
            int i = (" " + TypeIcons).IndexOf(key, StringComparison.Ordinal);
            if (i < 0) return GenericIcon;
            string rest = TypeIcons.Substring(i + key.Length - 1);
            int end = rest.IndexOf(' ');
            int n;
            return int.TryParse(end < 0 ? rest : rest.Substring(0, end), out n) ? n : GenericIcon;
        }

        /// <summary>An icon location for the registry: icon n of the colour in NppRT-icons.dll, or notepad++.exe's own
        /// icon when the folder has no NppRT-icons.dll. quoted: "path",index (DefaultIcon), else path,index.</summary>
        internal static string IconValue(string dir, int colour, int n, bool quoted)
        {
            string dll = Path.Combine(dir, IconsDll);
            bool ours = colour >= 0 && colour <= Classic && File.Exists(dll);
            string path = ours ? dll : Path.Combine(dir, Program.ExeName);
            string index = ours ? "-" + IconId(colour, n) : "0";
            return (quoted ? "\"" + path + "\"" : path) + "," + index;
        }

        /// <summary>The program icon of the colour, for a shortcut (index: minus the resource id).</summary>
        internal static void AppIconLocation(string dir, int colour, out string path, out int index)
        {
            string dll = Path.Combine(dir, IconsDll);
            if (colour >= 0 && colour <= Classic && File.Exists(dll)) { path = dll; index = -IconId(colour, AppIcon); }
            else { path = Path.Combine(dir, Program.ExeName); index = 0; }
        }

        /// <summary>The colour of the icons (HKCU\Software\Notepad++ RT\IconColour), -1 when none is saved.</summary>
        internal static int SavedIconColour()
        {
            try
            {
                using (var k = Registry.CurrentUser.OpenSubKey(Program.AppKey))
                {
                    object v = k != null ? k.GetValue("IconColour") : null;
                    if (v is int && (int)v >= 0 && (int)v <= Classic) return (int)v;
                }
            }
            catch { }
            return -1;
        }

        internal static void SaveIconColour(int colour)
        {
            using (var k = Registry.CurrentUser.CreateSubKey(Program.AppKey)) k.SetValue("IconColour", colour, RegistryValueKind.DWord);
        }

        /// <summary>The program icon in a colour, for the wizard's preview: its green shades (the chameleon, the grass)
        /// take the colour's hue, as make-icon-sets.py makes NppRT-icons.dll. Classic: as it is.</summary>
        internal static Bitmap Tint(Image src, int colour)
        {
            var bmp = new Bitmap(src);
            if (colour < 0 || colour >= Classic) return bmp;
            double ah, asat, al;
            ToHsl(Rgb[colour], out ah, out asat, out al);
            for (int y = 0; y < bmp.Height; y++)
                for (int x = 0; x < bmp.Width; x++)
                {
                    Color p = bmp.GetPixel(x, y);
                    if (p.A == 0) continue;
                    double h, s, l;
                    ToHsl((p.R << 16) | (p.G << 8) | p.B, out h, out s, out l);
                    if (s < 0.2 || h < 55 || h > 175) continue;
                    int c = FromHsl(ah, s * asat, l);
                    bmp.SetPixel(x, y, Color.FromArgb(p.A, (c >> 16) & 255, (c >> 8) & 255, c & 255));
                }
            return bmp;
        }

        private static void ToHsl(int rgb, out double h, out double s, out double l)
        {
            double r = ((rgb >> 16) & 255) / 255.0, g = ((rgb >> 8) & 255) / 255.0, b = (rgb & 255) / 255.0;
            double max = Math.Max(r, Math.Max(g, b)), min = Math.Min(r, Math.Min(g, b)), d = max - min;
            l = (max + min) / 2;
            if (d < 1e-9) { h = 0; s = 0; return; }
            s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
            if (max == r) h = 60 * ((g - b) / d) + (g < b ? 360 : 0);
            else if (max == g) h = 60 * ((b - r) / d) + 120;
            else h = 60 * ((r - g) / d) + 240;
        }

        private static int FromHsl(double h, double s, double l)
        {
            s = Math.Max(0, Math.Min(1, s));
            l = Math.Max(0, Math.Min(1, l));
            double c = (1 - Math.Abs(2 * l - 1)) * s, hp = (h % 360 + 360) % 360 / 60, x = c * (1 - Math.Abs(hp % 2 - 1));
            double r = 0, g = 0, b = 0;
            if (hp < 1) { r = c; g = x; } else if (hp < 2) { r = x; g = c; } else if (hp < 3) { g = c; b = x; }
            else if (hp < 4) { g = x; b = c; } else if (hp < 5) { r = x; b = c; } else { r = c; b = x; }
            double m = l - c / 2;
            return ((int)Math.Round((r + m) * 255) << 16) | ((int)Math.Round((g + m) * 255) << 8) | (int)Math.Round((b + m) * 255);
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

    /// <summary>Elevated processes: everything with UAC turned off, the built-in Administrator account, and
    /// "Run as administrator".</summary>
    internal static class Elevation
    {
        [DllImport("user32.dll")] private static extern IntPtr GetShellWindow();
        [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
        [DllImport("kernel32.dll", SetLastError = true)] private static extern IntPtr OpenProcess(int access, bool inherit, uint pid);
        [DllImport("kernel32.dll")] private static extern IntPtr GetCurrentProcess();
        [DllImport("kernel32.dll")] private static extern bool CloseHandle(IntPtr h);
        [DllImport("advapi32.dll", SetLastError = true)] private static extern bool OpenProcessToken(IntPtr process, int access, out IntPtr token);
        [DllImport("advapi32.dll", SetLastError = true)] private static extern bool GetTokenInformation(IntPtr token, int infoClass, out int info, int length, out int returned);
        private const int TokenElevation = 20, TOKEN_QUERY = 0x0008, PROCESS_QUERY_LIMITED_INFORMATION = 0x1000;

        private static bool Elevated(IntPtr process)
        {
            IntPtr token;
            if (!OpenProcessToken(process, TOKEN_QUERY, out token)) return false;
            try { int e, n; return GetTokenInformation(token, TokenElevation, out e, 4, out n) && e != 0; }
            finally { CloseHandle(token); }
        }

        internal static bool IsProcessElevated()
        {
            try { return Elevated(GetCurrentProcess()); } catch { return false; }
        }

        /// <summary>Explorer (the process of the shell window) runs elevated.</summary>
        internal static bool IsShellElevated()
        {
            try
            {
                IntPtr w = GetShellWindow();
                uint pid;
                if (w == IntPtr.Zero || GetWindowThreadProcessId(w, out pid) == 0 || pid == 0) return false;
                IntPtr h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid);
                if (h == IntPtr.Zero) return false;
                try { return Elevated(h); } finally { CloseHandle(h); }
            }
            catch { return false; }
        }
    }

    /// <summary>The Notepad++ RT this user has installed already (the uninstall entry's folder), for an update.</summary>
    internal static class Existing
    {
        internal static string Dir()
        {
            try
            {
                using (var k = Registry.CurrentUser.OpenSubKey(Program.UninstallKey))
                {
                    string loc = k != null ? k.GetValue("InstallLocation") as string : null;
                    if (!string.IsNullOrEmpty(loc) && SafeTarget.IsInstalledCopy(loc)) return loc.TrimEnd('\\');
                }
            }
            catch { }
            return null;
        }

        internal static string Version()
        {
            try { using (var k = Registry.CurrentUser.OpenSubKey(Program.UninstallKey)) return k != null ? k.GetValue("DisplayVersion") as string : null; }
            catch { return null; }
        }

        internal static string DesktopLink()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), Program.AppName + ".lnk");
        }
    }

    // ── payload: embedded gzip resources + payload.list (sha256 <TAB> size <TAB> relative name) ─────────────
    internal sealed class PayloadFile
    {
        public string Name, Sha256;
        public long Size;
    }

    internal static class Payload
    {
        internal static List<PayloadFile> List()
        {
            var list = new List<PayloadFile>();
            using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.list"))
            {
                if (s == null) throw new InvalidDataException("This Setup has no payload.list - it was not built by build-installer.ps1.");
                using (var r = new StreamReader(s, Encoding.UTF8))
                {
                    string line;
                    while ((line = r.ReadLine()) != null)
                    {
                        var f = line.Split('\t');
                        if (f.Length != 3) continue;
                        list.Add(new PayloadFile { Sha256 = f[0], Size = long.Parse(f[1]), Name = f[2] });
                    }
                }
            }
            return list;
        }

        internal static Stream Open(PayloadFile f)
        {
            var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload/" + f.Name.Replace('\\', '/') + ".gz");
            if (s == null) throw new InvalidDataException("Payload resource missing: " + f.Name);
            return new GZipStream(s, CompressionMode.Decompress);
        }

        internal static byte[] ReadAll(PayloadFile f)
        {
            using (var s = Open(f))
            using (var m = new MemoryStream())
            {
                Copy(s, m);
                return m.ToArray();
            }
        }

        internal static void Copy(Stream from, Stream to)
        {
            var buf = new byte[81920];
            int n;
            while ((n = from.Read(buf, 0, buf.Length)) > 0) to.Write(buf, 0, n);
        }

        internal static string Hex(byte[] h)
        {
            var sb = new StringBuilder(h.Length * 2);
            foreach (var b in h) sb.Append(b.ToString("x2"));
            return sb.ToString();
        }
    }

    // ── requirements (from Venetium's installer) ─────────────────────────────────────────────────────────────
    internal enum Level { Ok, Warn, Missing, Blocked }

    internal sealed class Req
    {
        public Level Level;
        public string Text, Fix, Url;
    }

    internal static class Requirements
    {
        internal const ushort X86 = 0x14c, X64 = 0x8664, ArmNt = 0x1c4, Arm = 0x1c0, Arm64 = 0xaa64;

        [StructLayout(LayoutKind.Sequential)]
        private struct OSVERSIONINFOEX
        {
            public int dwOSVersionInfoSize, dwMajorVersion, dwMinorVersion, dwBuildNumber, dwPlatformId;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string szCSDVersion;
            public ushort wServicePackMajor, wServicePackMinor, wSuiteMask;
            public byte wProductType, wReserved;
        }
        [DllImport("ntdll.dll")] private static extern int RtlGetVersion(ref OSVERSIONINFOEX v);

        internal static Version OsVersion()
        {
            try
            {
                var v = new OSVERSIONINFOEX { dwOSVersionInfoSize = Marshal.SizeOf(typeof(OSVERSIONINFOEX)) };
                if (RtlGetVersion(ref v) == 0) return new Version(v.dwMajorVersion, v.dwMinorVersion, v.dwBuildNumber);
            }
            catch { }
            return Environment.OSVersion.Version;
        }

        internal static string OsArch()
        {
            return (Environment.GetEnvironmentVariable("PROCESSOR_ARCHITEW6432")
                    ?? Environment.GetEnvironmentVariable("PROCESSOR_ARCHITECTURE") ?? "").ToUpperInvariant();
        }

        internal static string MachineName(ushort m)
        {
            switch (m)
            {
                case X86: return "x86";
                case X64: return "x64";
                case ArmNt: case Arm: return "ARM32";
                case Arm64: return "ARM64";
                default: return "machine 0x" + m.ToString("X");
            }
        }

        private static string OsArchName(string a)
        {
            switch (a) { case "AMD64": return "x64"; case "X86": return "x86"; case "ARM": return "ARM32"; case "ARM64": return "ARM64"; default: return a; }
        }

        internal static string CannotRun(ushort m, string os, Version ver)
        {
            switch (m)
            {
                case X86: return os == "ARM" ? "ARM32 Windows cannot run x86 programs" : null;
                case X64:
                    if (os == "AMD64") return null;
                    if (os == "ARM64") return ver.Build >= 22000 ? null : "Windows 10 on ARM64 cannot run x64 programs (Windows 11 can)";
                    return OsArchName(os) + " Windows cannot run x64 programs";
                case ArmNt: case Arm:
                    if (os == "ARM") return null;
                    if (os == "ARM64") return ver.Build >= 26100 ? "Windows 11 24H2 and later no longer run 32-bit ARM programs" : null;
                    return OsArchName(os) + " Windows cannot run ARM32 programs";
                case Arm64: return os == "ARM64" ? null : OsArchName(os) + " Windows cannot run ARM64 programs";
                default: return "unknown machine type 0x" + m.ToString("X");
            }
        }

        internal static string SystemDirFor(ushort m, string os)
        {
            string win = Environment.GetFolderPath(Environment.SpecialFolder.Windows);
            string native = Path.Combine(win, Environment.Is64BitOperatingSystem && !Environment.Is64BitProcess ? "Sysnative" : "System32");
            switch (m)
            {
                case X86: return os == "X86" ? native : Path.Combine(win, "SysWOW64");
                case ArmNt: case Arm: return os == "ARM" ? native : Path.Combine(win, "SysArm32");
                default: return native;
            }
        }

        internal static bool ParsePe(byte[] b, out ushort machine, out List<string> imports)
        {
            machine = 0; imports = new List<string>();
            try
            {
                if (b.Length < 0x40 || b[0] != 'M' || b[1] != 'Z') return false;
                int pe = BitConverter.ToInt32(b, 0x3C);
                if (pe < 0 || pe + 24 > b.Length || b[pe] != 'P' || b[pe + 1] != 'E' || b[pe + 2] != 0 || b[pe + 3] != 0) return false;
                machine = BitConverter.ToUInt16(b, pe + 4);
                int nsec = BitConverter.ToUInt16(b, pe + 6);
                int optSize = BitConverter.ToUInt16(b, pe + 20);
                int opt = pe + 24;
                bool plus = BitConverter.ToUInt16(b, opt) == 0x20b;
                int numDirs = BitConverter.ToInt32(b, opt + (plus ? 108 : 92));
                if (numDirs < 2) return true;
                uint impRva = BitConverter.ToUInt32(b, opt + (plus ? 112 : 96) + 8);
                if (impRva == 0) return true;
                int secs = opt + optSize;
                Func<uint, int> off = rva =>
                {
                    for (int i = 0; i < nsec; i++)
                    {
                        int s = secs + 40 * i;
                        uint vs = BitConverter.ToUInt32(b, s + 8), va = BitConverter.ToUInt32(b, s + 12);
                        uint raw = BitConverter.ToUInt32(b, s + 16), ptr = BitConverter.ToUInt32(b, s + 20);
                        uint size = Math.Max(vs, raw);
                        if (rva >= va && rva < va + size) return (int)(rva - va + ptr);
                    }
                    return -1;
                };
                for (int d = off(impRva); d >= 0 && d + 20 <= b.Length && imports.Count < 1024; d += 20)
                {
                    uint nameRva = BitConverter.ToUInt32(b, d + 12), first = BitConverter.ToUInt32(b, d + 16);
                    if (nameRva == 0 && first == 0) break;
                    int n = off(nameRva);
                    if (n < 0) break;
                    int e = n;
                    while (e < b.Length && b[e] != 0) e++;
                    imports.Add(Encoding.ASCII.GetString(b, n, e - n));
                }
                return true;
            }
            catch { return true; }
        }

        internal static List<Req> Check(Func<string, bool> exists)
        {
            if (exists == null) exists = File.Exists;
            var reqs = new List<Req>();
            string os = OsArch();
            Version ver = OsVersion();
            reqs.Add(new Req { Level = Level.Ok, Text = "Windows " + ver + " on " + OsArchName(os) + "; this package: " + Info.Flavor });
            var names = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var files = Payload.List();
            foreach (var f in files) names.Add(Path.GetFileName(f.Name));
            var blocked = new List<string>();
            var missing = new SortedDictionary<string, List<string>>(StringComparer.OrdinalIgnoreCase);
            int sysChecked = 0;
            foreach (var f in files)
            {
                string ext = Path.GetExtension(f.Name).ToLowerInvariant();
                if (ext != ".exe" && ext != ".dll" && ext != ".sfx") continue;
                ushort m; List<string> imps;
                if (!ParsePe(Payload.ReadAll(f), out m, out imps)) continue;
                if (imps.Count == 1 && Program.Eq(imps[0], "mscoree.dll")) continue;   // MSIL
                string why = CannotRun(m, os, ver);
                if (why != null) { blocked.Add(Path.GetFileName(f.Name) + " (" + MachineName(m) + "): " + why); continue; }
                foreach (var dll in imps)
                {
                    if (names.Contains(dll)) continue;
                    if (dll.StartsWith("api-ms-", StringComparison.OrdinalIgnoreCase) || dll.StartsWith("ext-ms-", StringComparison.OrdinalIgnoreCase)) continue;
                    sysChecked++;
                    if (exists(Path.Combine(SystemDirFor(m, os), dll))) continue;
                    List<string> users;
                    if (!missing.TryGetValue(dll, out users)) missing[dll] = users = new List<string>();
                    if (!users.Contains(Path.GetFileName(f.Name))) users.Add(Path.GetFileName(f.Name));
                }
            }
            if (blocked.Count > 0)
                reqs.Add(new Req
                {
                    Level = Level.Blocked,
                    Text = "This package's programs cannot run on this PC:\n    " + string.Join("\n    ", blocked.ToArray()),
                    Fix = "Use the Notepad++ RT Setup for this PC's processor."
                });
            foreach (var kv in missing)
                reqs.Add(new Req { Level = Level.Missing, Text = "Windows component " + kv.Key + " is missing - needed by " + string.Join(", ", kv.Value.ToArray()), Fix = "This Windows edition lacks it; the program that needs it will not start" });
            if (blocked.Count == 0 && missing.Count == 0)
                reqs.Add(new Req { Level = Level.Ok, Text = "Windows components the programs use: all present (static C runtime, no redistributable needed)" });
            // where the Explorer context menu goes (ShellExt.MachineWide)
            bool shellElevated = Elevation.IsShellElevated();
            if (!shellElevated)
                reqs.Add(new Req { Level = Level.Ok, Text = "Explorer context menu: registered for this user (no admin rights needed)" });
            else if (Elevation.IsProcessElevated())
                reqs.Add(new Req { Level = Level.Ok, Text = "Explorer context menu: registered for all users, because Explorer runs elevated here (UAC is off, or this is the built-in Administrator account) and Windows ignores per-user menus then" });
            else
                reqs.Add(new Req { Level = Level.Warn, Text = "Explorer runs elevated here, so a per-user context menu will not show", Fix = "Run Setup as administrator, so it can register the menu for all users" });
            return reqs;
        }

        internal static int ExitCode(List<Req> reqs)
        {
            int code = 0;
            foreach (var r in reqs)
            {
                if (r.Level == Level.Blocked) return 2;
                if (r.Level == Level.Missing || r.Level == Level.Warn) code = 3;
            }
            return code;
        }

        internal static string Tag(Level l)
        {
            switch (l) { case Level.Ok: return "[ OK ]"; case Level.Warn: return "[WARN]"; case Level.Missing: return "[MISSING]"; default: return "[CANNOT RUN]"; }
        }

        internal static string Format(List<Req> reqs)
        {
            var sb = new StringBuilder();
            foreach (var r in reqs)
            {
                sb.Append(Tag(r.Level)).Append(' ').Append(r.Text.Replace("\n", "\r\n")).Append("\r\n");
                if (r.Fix != null) sb.Append("      -> ").Append(r.Fix).Append("\r\n");
                if (r.Url != null) sb.Append("      ").Append(r.Url).Append("\r\n");
            }
            return sb.ToString();
        }
    }

    // ── files in use: Notepad++ RT programs running from the install folder ─────────────────────────────────────
    internal static class InUse
    {
        [DllImport("kernel32.dll", SetLastError = true)] private static extern IntPtr OpenProcess(int access, bool inherit, int pid);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        private static extern bool QueryFullProcessImageName(IntPtr h, int flags, StringBuilder name, ref int size);
        [DllImport("kernel32.dll")] private static extern bool CloseHandle(IntPtr h);
        private const int PROCESS_QUERY_LIMITED_INFORMATION = 0x1000;

        private static string ImagePath(Process p)
        {
            IntPtr h = IntPtr.Zero;
            try
            {
                h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, p.Id);
                if (h == IntPtr.Zero) return null;
                var sb = new StringBuilder(1024); int n = sb.Capacity;
                return QueryFullProcessImageName(h, 0, sb, ref n) ? sb.ToString() : null;
            }
            catch { return null; }
            finally { if (h != IntPtr.Zero) CloseHandle(h); }
        }

        /// <summary>Null when no Notepad++ RT program runs from <paramref name="dir"/>, else a sentence saying one does.
        /// They are the user's to close; nothing is ever killed. (Explorer holding NppShellRT.dll is fine: Setup renames
        /// that file instead.)</summary>
        internal static string Check(string dir)
        {
            if (!Directory.Exists(dir)) return null;
            string full;
            try { full = Path.GetFullPath(dir).TrimEnd('\\') + "\\"; } catch { return null; }
            foreach (var name in new[] { Program.ExeName, @"updater\gup.exe" })
            {
                string exe = Path.Combine(full, name);
                if (!File.Exists(exe)) continue;
                try { using (new FileStream(exe, FileMode.Open, FileAccess.ReadWrite, FileShare.Read)) { } }
                catch (IOException ex) when (!(ex is FileNotFoundException) && !(ex is DirectoryNotFoundException))
                { return Program.AppName + " (" + name + ") is running from " + dir + "."; }
                catch { }
            }
            foreach (var pn in Program.ProcessNames)
                foreach (var p in Process.GetProcessesByName(pn))
                {
                    try
                    {
                        if (p.Id == Process.GetCurrentProcess().Id) continue;
                        string img = ImagePath(p);
                        if (img != null && img.StartsWith(full, StringComparison.OrdinalIgnoreCase))
                            return Program.AppName + " (" + Path.GetFileName(img) + ") is running from " + dir + ".";
                    }
                    finally { p.Dispose(); }
                }
            return null;
        }
    }

    /// <summary>Where Setup may write and what it may delete (Venetium's folder guard, CS-Ray review finding #1/#2).</summary>
    internal static class SafeTarget
    {
        internal static string Problem(string dir)
        {
            string full;
            try { full = Path.GetFullPath((dir ?? "").Trim()).TrimEnd('\\'); }
            catch (Exception ex) { return "Not a usable folder: " + ex.Message; }
            if (full.Length == 0) return "Choose an install folder.";
            if (full.IndexOfAny(new[] { '%', '^', '&' }) >= 0) return "The folder name can't contain %, ^ or &.";   // the clean-up command is cmd
            string root = (Path.GetPathRoot(full) ?? "").TrimEnd('\\');
            if (root.Length == 0 || root.Equals(full, StringComparison.OrdinalIgnoreCase)) return "Choose a folder for " + Program.AppName + ", not a whole drive.";
            foreach (var f in Protected())
                if (f.Equals(full, StringComparison.OrdinalIgnoreCase))
                    return full + " is a system or personal folder. Choose a folder of its own, e.g. " + Path.Combine(full, Program.InstallFolderName) + ".";
            if (!Directory.Exists(full) || IsEmpty(full) || IsInstalledCopy(full)) return null;
            return full + " already holds other files. Choose an empty folder, or the folder " + Program.AppName + " is installed in.";
        }

        internal static bool IsInstalledCopy(string dir)
        {
            try { return File.Exists(Path.Combine(dir, "uninstall.exe")) && File.Exists(Path.Combine(dir, Program.ExeName)); }
            catch { return false; }
        }

        private static bool IsEmpty(string dir)
        {
            try { using (var e = Directory.EnumerateFileSystemEntries(dir).GetEnumerator()) return !e.MoveNext(); }
            catch { return false; }
        }

        private static IEnumerable<string> Protected()
        {
            var sf = new[]
            {
                Environment.SpecialFolder.Windows, Environment.SpecialFolder.System, Environment.SpecialFolder.ProgramFiles,
                Environment.SpecialFolder.ProgramFilesX86, Environment.SpecialFolder.UserProfile, Environment.SpecialFolder.DesktopDirectory,
                Environment.SpecialFolder.MyDocuments, Environment.SpecialFolder.MyMusic, Environment.SpecialFolder.MyPictures,
                Environment.SpecialFolder.MyVideos, Environment.SpecialFolder.ApplicationData, Environment.SpecialFolder.LocalApplicationData,
                Environment.SpecialFolder.CommonApplicationData, Environment.SpecialFolder.Programs, Environment.SpecialFolder.StartMenu,
                Environment.SpecialFolder.Startup, Environment.SpecialFolder.Favorites,
            };
            var list = new List<string>();
            foreach (var f in sf)
            {
                try { string p = Environment.GetFolderPath(f); if (!string.IsNullOrEmpty(p)) list.Add(Path.GetFullPath(p).TrimEnd('\\')); } catch { }
            }
            try
            {
                string profile = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
                if (!string.IsNullOrEmpty(profile)) list.Add(Path.Combine(profile, "Downloads"));
                string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                if (!string.IsNullOrEmpty(local)) list.Add(Path.Combine(local, "Programs"));
            }
            catch { }
            return list;
        }
    }

    // ── registry helpers (HKCU only) ───────────────────────────────────────────────────────────────────────────
    internal static class Reg
    {
        /// <summary>Deletes HKCU\<paramref name="key"/> only when it has no subkeys and no values.</summary>
        internal static void DeleteIfEmpty(string key)
        {
            try
            {
                using (var k = Registry.CurrentUser.OpenSubKey(key))
                {
                    if (k == null || k.SubKeyCount > 0 || k.ValueCount > 0) return;
                }
                Registry.CurrentUser.DeleteSubKey(key, false);
            }
            catch { }
        }

        internal static string Default(string key)
        {
            try { using (var k = Registry.CurrentUser.OpenSubKey(key)) return k != null ? k.GetValue("") as string : null; }
            catch { return null; }
        }
    }

    // ── the Explorer context menu: NppShellRT.dll, the same keys as its DllRegisterServer ───────────────────────────
    internal static class ShellExt
    {
        internal const string Clsid = "{6C0B1F57-3E26-4B7A-9F4E-5D2A8C7E41B3}";
        private const string Name = "Notepad++ RT Shell Extension";
        private const string Handler = "Notepad++ RT";
        private const string Classes = @"Software\Classes\";
        private const string ClsidKey = Classes + @"CLSID\" + Clsid;
        private const string Approved = @"Software\Microsoft\Windows\CurrentVersion\Shell Extensions\Approved";
        private const string Cached = @"Software\Microsoft\Windows\CurrentVersion\Shell Extensions\Cached";
        private static readonly string[] MenuClasses = { "*" };            // files (Notepad++ edits files)
        private static readonly string[] DragDropClasses = { };
        private static readonly string[] AllClasses = { "*", "Folder", "Directory", "Drive" };

        /// <summary>Per user (HKCU), as a rule. An elevated Explorer - UAC turned off, or the built-in Administrator
        /// account - never uses per-user COM classes, so there the same keys go to HKLM; Setup started from that
        /// Explorer is elevated too, so it can write them. (regsvr32 NppShellRT.dll does the same.)</summary>
        internal static bool MachineWide()
        {
            return Elevation.IsShellElevated() && Elevation.IsProcessElevated();
        }

        internal static void Register(string dll)
        {
            bool machine = MachineWide();
            if (machine) UnregisterUser();   // would only be in the way
            RegistryKey root = machine ? Registry.LocalMachine : Registry.CurrentUser;
            using (var k = root.CreateSubKey(ClsidKey))
            {
                k.SetValue("", Name);
                using (var i = k.CreateSubKey("InprocServer32"))
                {
                    i.SetValue("", dll);
                    i.SetValue("ThreadingModel", "Apartment");
                }
            }
            using (var a = root.CreateSubKey(Approved)) a.SetValue(Clsid, Name);
            foreach (var c in MenuClasses)
                using (var h = root.CreateSubKey(Classes + c + @"\shellex\ContextMenuHandlers\" + Handler)) h.SetValue("", Clsid);
            foreach (var c in DragDropClasses)
                using (var h = root.CreateSubKey(Classes + c + @"\shellex\DragDropHandlers\" + Handler)) h.SetValue("", Clsid);
        }

        /// <summary>The NppShellRT.dll the registration points at (per user, else machine-wide), or null.</summary>
        internal static string RegisteredDll()
        {
            string user = Reg.Default(ClsidKey + @"\InprocServer32");
            if (user != null) return user;
            try { using (var k = Registry.LocalMachine.OpenSubKey(ClsidKey + @"\InprocServer32")) return k != null ? k.GetValue("") as string : null; }
            catch { return null; }
        }

        /// <summary>Both registrations: per user, and machine-wide (that needs admin rights, which an elevated
        /// Explorer's uninstall has; only Notepad++ RT's own keys there, the shared parent keys stay).</summary>
        internal static void Unregister()
        {
            UnregisterUser();
            try
            {
                foreach (var c in AllClasses)
                    foreach (var t in new[] { "ContextMenuHandlers", "DragDropHandlers" })
                    {
                        string hk = Classes + c + @"\shellex\" + t + @"\" + Handler;
                        string v = null;
                        using (var k = Registry.LocalMachine.OpenSubKey(hk)) if (k != null) v = k.GetValue("") as string;
                        if (string.Equals(v, Clsid, StringComparison.OrdinalIgnoreCase))
                            try { Registry.LocalMachine.DeleteSubKeyTree(hk, false); } catch { }
                    }
                using (var k = Registry.LocalMachine.OpenSubKey(ClsidKey))
                    if (k != null)
                        try { Registry.LocalMachine.DeleteSubKeyTree(ClsidKey, false); } catch { }
                try { using (var a = Registry.LocalMachine.OpenSubKey(Approved, true)) if (a != null) a.DeleteValue(Clsid, false); } catch { }
            }
            catch { }
        }

        private static void UnregisterUser()
        {
            foreach (var c in AllClasses)
                foreach (var t in new[] { "ContextMenuHandlers", "DragDropHandlers" })
                {
                    string hk = Classes + c + @"\shellex\" + t + @"\" + Handler;
                    if (string.Equals(Reg.Default(hk), Clsid, StringComparison.OrdinalIgnoreCase))
                        try { Registry.CurrentUser.DeleteSubKeyTree(hk, false); } catch { }
                    Reg.DeleteIfEmpty(Classes + c + @"\shellex\" + t);
                }
            foreach (var c in AllClasses)
            {
                Reg.DeleteIfEmpty(Classes + c + @"\shellex");
                Reg.DeleteIfEmpty(Classes + c);
            }
            try { Registry.CurrentUser.DeleteSubKeyTree(ClsidKey, false); } catch { }
            Reg.DeleteIfEmpty(Classes + "CLSID");
            try { using (var a = Registry.CurrentUser.OpenSubKey(Approved, true)) if (a != null) a.DeleteValue(Clsid, false); } catch { }
            Reg.DeleteIfEmpty(Approved);
            try
            {
                using (var k = Registry.CurrentUser.OpenSubKey(Cached, true))
                    if (k != null)
                        foreach (var v in k.GetValueNames())
                            if (v.StartsWith(Clsid, StringComparison.OrdinalIgnoreCase)) k.DeleteValue(v, false);
            }
            catch { }
        }
    }

    // ── "Open with": a ProgID Notepad++RT.<ext> per text/code type, never the default app ─────────────────────────
    internal static class FileAssoc
    {
        private const string Prefix = "Notepad++RT.";
        private const string NppProgId = "Notepad++RT_file";   // Notepad++ RT's own Preferences > File Association
        private const string Classes = @"Software\Classes\";
        private const string CapKey = Program.AppKey + @"\Capabilities";
        private const string RegAppsKey = @"Software\RegisteredApplications";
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
                    using (var o = k.CreateSubKey(@"shell\open")) o.SetValue("FriendlyAppName", Program.AppName);
                    using (var c = k.CreateSubKey(@"shell\open\command")) c.SetValue("", "\"" + exe + "\" \"%1\"");
                }
                using (var ow = Registry.CurrentUser.CreateSubKey(Classes + "." + t + @"\OpenWithProgids"))
                    ow.SetValue(Prefix + t, new byte[0], RegistryValueKind.None);
            }
            SHChangeNotify(SHCNE_ASSOCCHANGED, 0, IntPtr.Zero, IntPtr.Zero);
        }

        /// <summary>The notepad++.exe the Notepad++RT.txt ProgID opens, or null.</summary>
        internal static string RegisteredExe()
        {
            string cmd = Reg.Default(Classes + Prefix + @"txt\shell\open\command");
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
            bool ownFile = Uninstaller.Inside(ExeOf(Reg.Default(Classes + NppProgId + @"\shell\open\command")), dir);
            try
            {
                using (var cls = Registry.CurrentUser.OpenSubKey(@"Software\Classes"))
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
                    using (var ow = Registry.CurrentUser.OpenSubKey(key + @"\OpenWithProgids", true))
                        if (ow != null)
                            foreach (var v in ow.GetValueNames())
                                if (v.StartsWith(Prefix, StringComparison.OrdinalIgnoreCase) || (ownFile && Program.Eq(v, NppProgId))) ow.DeleteValue(v, false);
                    Reg.DeleteIfEmpty(key + @"\OpenWithProgids");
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

    // ── files Explorer still has loaded (NppShellRT.dll): renamed *.rtold, deleted at the next sign-in ─────────────
    internal static class Locked
    {
        private const string RunOnce = @"Software\Microsoft\Windows\CurrentVersion\RunOnce";
        private const string ValueName = "Notepad++ RT clean-up";

        /// <summary>Deletes <paramref name="path"/>; when it is in use, renames it to *.rtold beside it and asks
        /// Windows to delete it at the next sign-in. False when it could neither be deleted nor renamed.</summary>
        internal static bool DeleteOrRetire(string path)
        {
            if (!File.Exists(path)) return true;
            try { File.Delete(path); return true; }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
            try
            {
                string old = path + "." + DateTime.UtcNow.Ticks.ToString("x") + ".rtold";
                File.Move(path, old);
                ScheduleCleanup(Path.GetDirectoryName(path));
                return true;
            }
            catch { return false; }
        }

        internal static void ScheduleCleanup(string dir)
        {
            try
            {
                using (var k = Registry.CurrentUser.CreateSubKey(RunOnce))
                    k.SetValue(ValueName, "cmd.exe /c del /f /q \"" + Path.Combine(dir, "*.rtold") + "\" & rmdir \"" + dir + "\"");
            }
            catch { }
        }

        /// <summary>Old *.rtold files of an earlier upgrade that can go now.</summary>
        internal static void CleanOld(string dir)
        {
            try { foreach (var f in Directory.GetFiles(dir, "*.rtold")) try { File.Delete(f); } catch { } } catch { }
        }
    }

    internal static class Installer
    {
        internal static void Install(string targetDir, Options opt, Action<string> progress)
        {
            Report(progress, "Preparing...");
            string refused = SafeTarget.Problem(targetDir);
            if (refused != null) throw new InvalidOperationException(refused);
            targetDir = Path.GetFullPath(targetDir.Trim()).TrimEnd('\\');
            var files = Payload.List();
            if (!files.Exists(f => Program.Eq(f.Name, Program.ExeName))) throw new InvalidDataException("This Setup carries no " + Program.ExeName + ".");

            // PASS 1 - verify the whole package before touching the folder
            Report(progress, "Checking the package...");
            using (var sha = SHA256.Create())
                foreach (var f in files)
                {
                    byte[] h;
                    using (var src = Payload.Open(f)) h = sha.ComputeHash(src);
                    if (!string.Equals(Payload.Hex(h), f.Sha256, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException(f.Name + " in this Setup is damaged (SHA-256 " + Payload.Hex(h) + ", expected " + f.Sha256 + "). Download Setup again.");
                }

            // PASS 2 - each file as <name>.new, verified, then swapped in. A file Explorer has loaded (NppShellRT.dll on an
            // upgrade) cannot be deleted, but it can be renamed: it goes to *.rtold and is removed at the next sign-in.
            Directory.CreateDirectory(targetDir);
            Locked.CleanOld(targetDir);
            int i = 0;
            using (var sha = SHA256.Create())
                foreach (var f in files)
                {
                    Report(progress, "Installing " + (++i) + " of " + files.Count + ": " + f.Name);
                    string dest = Path.Combine(targetDir, f.Name);
                    string d = Path.GetDirectoryName(dest);
                    if (!string.IsNullOrEmpty(d)) Directory.CreateDirectory(d);
                    string tmp = dest + ".new";
                    try
                    {
                        byte[] h;
                        using (var src = Payload.Open(f))
                        using (var os = new FileStream(tmp, FileMode.Create, FileAccess.Write, FileShare.None))
                        using (var cs = new CryptoStream(os, sha, CryptoStreamMode.Write))
                        {
                            Payload.Copy(src, cs);
                            cs.FlushFinalBlock();
                            h = sha.Hash;
                        }
                        sha.Initialize();
                        if (!string.Equals(Payload.Hex(h), f.Sha256, StringComparison.OrdinalIgnoreCase))
                            throw new InvalidDataException(f.Name + " did not extract intact (SHA-256 " + Payload.Hex(h) + ", expected " + f.Sha256 + ").");
                        if (!Locked.DeleteOrRetire(dest))
                            throw new IOException(dest + " is in use and cannot be replaced. Close the program that uses it, then try again.");
                        File.Move(tmp, dest);
                    }
                    catch
                    {
                        try { if (File.Exists(tmp)) File.Delete(tmp); } catch { }
                        throw;
                    }
                }

            string exe = Path.Combine(targetDir, Program.ExeName);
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
            using (var k = Registry.CurrentUser.CreateSubKey(Program.AppKey)) k.SetValue("Path", targetDir + "\\");
            string dll = Path.Combine(targetDir, "NppShellRT.dll");
            if (opt.Menu && File.Exists(dll)) ShellExt.Register(dll);
            else if (Uninstaller.Inside(ShellExt.RegisteredDll(), targetDir)) ShellExt.Unregister();
            if (opt.OpenWith) FileAssoc.Register(targetDir, icons);
            else if (Uninstaller.Inside(FileAssoc.RegisteredExe(), targetDir)) FileAssoc.Unregister(targetDir);
            RegisterUninstall(targetDir, Colours.IconValue(targetDir, icons, Colours.AppIcon, false), uninst);
            Report(progress, "Done.");
        }

        private static void RegisterUninstall(string dir, string displayIcon, string uninst)
        {
            try
            {
                using (var k = Registry.CurrentUser.CreateSubKey(Program.UninstallKey))
                {
                    if (k == null) return;
                    k.SetValue("DisplayName", Program.AppName);
                    k.SetValue("DisplayVersion", Info.AppVersion);
                    k.SetValue("Publisher", Program.Publisher);
                    k.SetValue("Comments", "unofficial ARM32 port of Notepad++ by Don Ho; " + Info.Flavor + " package");
                    k.SetValue("URLInfoAbout", "https://github.com/hamed7ir/npp-rt");
                    k.SetValue("DisplayIcon", displayIcon);
                    k.SetValue("InstallLocation", dir);
                    k.SetValue("UninstallString", "\"" + uninst + "\" --uninstall \"" + dir + "\"");
                    k.SetValue("QuietUninstallString", "\"" + uninst + "\" --uninstall \"" + dir + "\" --silent");
                    k.SetValue("NoModify", 1, RegistryValueKind.DWord);
                    k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
                    try { k.SetValue("EstimatedSize", (int)DirSizeKB(dir), RegistryValueKind.DWord); } catch { }
                }
            }
            catch { }
        }

        private static long DirSizeKB(string dir)
        {
            long total = 0;
            foreach (var f in Directory.GetFiles(dir, "*", SearchOption.AllDirectories))
                try { total += new FileInfo(f).Length; } catch { }
            return total / 1024;
        }

        private static void Report(Action<string> p, string s) { if (p != null) p(s); }
    }

    /// <summary>The files Setup owns in an install folder: the payload's, uninstall.exe, and *.new / *.rtold leftovers.</summary>
    internal static class Owned
    {
        internal static void RemoveAll(string dir, List<PayloadFile> files)
        {
            foreach (var f in files)
            {
                Locked.DeleteOrRetire(Path.Combine(dir, f.Name));
                Del(Path.Combine(dir, f.Name + ".new"));
            }
            Locked.CleanOld(dir);
            RemoveEmptySubdirs(dir, files);
        }

        private static void RemoveEmptySubdirs(string dir, List<PayloadFile> files)
        {
            string root;
            try { root = Path.GetFullPath(dir).TrimEnd('\\'); } catch { return; }
            var subs = new List<string>();
            foreach (var f in files)
            {
                string d;
                try { d = Path.GetFullPath(Path.GetDirectoryName(Path.Combine(root, f.Name))).TrimEnd('\\'); } catch { continue; }
                while (!string.IsNullOrEmpty(d) && !d.Equals(root, StringComparison.OrdinalIgnoreCase) &&
                       d.StartsWith(root + "\\", StringComparison.OrdinalIgnoreCase))
                {
                    if (!subs.Exists(s => s.Equals(d, StringComparison.OrdinalIgnoreCase))) subs.Add(d);
                    try { d = Path.GetDirectoryName(d).TrimEnd('\\'); } catch { break; }
                }
            }
            subs.Sort((a, b) => b.Length.CompareTo(a.Length));
            foreach (var sub in subs) { try { Directory.Delete(sub, false); } catch { } }
        }

        private static void Del(string f) { try { if (File.Exists(f)) File.Delete(f); } catch { } }
    }

    internal static class Uninstaller
    {
        internal static bool Run(string dir)
        {
            if (!SafeTarget.IsInstalledCopy(dir)) return false;
            // only what points INTO this folder: another copy of Notepad++ RT may own the same names
            RemoveShortcutIfOurs(Path.Combine(Program.StartMenuFolder(), Program.AppName + ".lnk"), dir);
            RemoveShortcutIfOurs(Existing.DesktopLink(), dir);
            if (Inside(ShellExt.RegisteredDll(), dir)) ShellExt.Unregister();
            if (Inside(FileAssoc.RegisteredExe(), dir) || FileAssoc.RegisteredExe() == null) FileAssoc.Unregister(dir);
            string path = null;
            try { using (var k = Registry.CurrentUser.OpenSubKey(Program.AppKey)) path = k != null ? k.GetValue("Path") as string : null; } catch { }
            if (path == null || Inside(path, dir))
                try { Registry.CurrentUser.DeleteSubKeyTree(Program.AppKey, false); } catch { }   // Path, the update check's values
            RemoveUninstallKeyIfOurs(dir);
            Owned.RemoveAll(dir, Payload.List());
            SelfDeleteDir(dir);
            return true;
        }

        internal static bool Inside(string path, string dir)
        {
            if (string.IsNullOrEmpty(path) || string.IsNullOrEmpty(dir)) return false;
            try
            {
                string d = Path.GetFullPath(dir).TrimEnd('\\');
                string p = Path.GetFullPath(path.Trim().Trim('"')).TrimEnd('\\');
                return p.Equals(d, StringComparison.OrdinalIgnoreCase) || p.StartsWith(d + "\\", StringComparison.OrdinalIgnoreCase);
            }
            catch { return false; }
        }

        internal static void RemoveShortcutIfOurs(string lnk, string dir)
        {
            try { if (File.Exists(lnk) && Inside(Shortcut.TargetOf(lnk), dir)) File.Delete(lnk); } catch { }
        }

        private static void RemoveUninstallKeyIfOurs(string dir)
        {
            try
            {
                string loc;
                using (var k = Registry.CurrentUser.OpenSubKey(Program.UninstallKey))
                    loc = k != null ? k.GetValue("InstallLocation") as string : null;
                if (Inside(loc, dir) && Inside(dir, loc)) Registry.CurrentUser.DeleteSubKeyTree(Program.UninstallKey);
            }
            catch { }
        }

        private static void SelfDeleteDir(string dir)
        {
            try
            {
                // uninstall.exe may run from inside the folder: a detached cmd tries once a second, for up to 15 s, to
                // delete it (it is locked until this process has ended), then removes the folder only if it is empty
                // now (rmdir without /s). Its working folder is System32, never the folder.
                string u = Path.Combine(dir, "uninstall.exe");
                var psi = new ProcessStartInfo("cmd.exe",
                    "/c for /l %i in (1,1,15) do (ping 127.0.0.1 -n 2 >nul & del /f /q \"" + u + "\" 2>nul & " +
                    "if not exist \"" + u + "\" (rmdir \"" + dir + "\" 2>nul & exit /b 0))");
                psi.WorkingDirectory = Environment.GetFolderPath(Environment.SpecialFolder.System);
                psi.CreateNoWindow = true; psi.UseShellExecute = false; psi.WindowStyle = ProcessWindowStyle.Hidden;
                Process.Start(psi);
            }
            catch { }
        }
    }

    /// <summary>Creates and reads .lnk files through the shell's IShellLink COM object (works on the RT desktop).</summary>
    internal static class Shortcut
    {
        /// <summary>iconIndex: an icon's index in iconPath, or minus its resource id.</summary>
        internal static void Create(string lnkPath, string target, string args, string workDir, string iconPath, int iconIndex, string desc)
        {
            try
            {
                var link = (IShellLinkW)new CShellLink();
                link.SetPath(target);
                if (!string.IsNullOrEmpty(args)) link.SetArguments(args);
                if (!string.IsNullOrEmpty(workDir)) link.SetWorkingDirectory(workDir);
                if (!string.IsNullOrEmpty(iconPath)) link.SetIconLocation(iconPath, iconIndex);
                if (!string.IsNullOrEmpty(desc)) link.SetDescription(desc);
                ((IPersistFile)link).Save(lnkPath, true);
            }
            catch { }
        }

        internal static string TargetOf(string lnkPath)
        {
            try
            {
                var link = (IShellLinkW)new CShellLink();
                ((IPersistFile)link).Load(lnkPath, 0);
                var sb = new StringBuilder(1024);
                link.GetPath(sb, sb.Capacity, IntPtr.Zero, 0);
                return sb.Length > 0 ? sb.ToString() : null;
            }
            catch { return null; }
        }

        [ComImport, Guid("00021401-0000-0000-C000-000000000046")]
        private class CShellLink { }

        [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
        private interface IShellLinkW
        {
            void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszFile, int cch, IntPtr pfd, int fFlags);
            void GetIDList(out IntPtr ppidl);
            void SetIDList(IntPtr pidl);
            void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszName, int cch);
            void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string pszName);
            void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszDir, int cch);
            void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string pszDir);
            void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszArgs, int cch);
            void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string pszArgs);
            void GetHotkey(out short pwHotkey);
            void SetHotkey(short wHotkey);
            void GetShowCmd(out int piShowCmd);
            void SetShowCmd(int iShowCmd);
            void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszIconPath, int cch, out int piIcon);
            void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string pszIconPath, int iIcon);
            void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string pszPathRel, int dwReserved);
            void Resolve(IntPtr hwnd, int fFlags);
            void SetPath([MarshalAs(UnmanagedType.LPWStr)] string pszFile);
        }

        [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("0000010b-0000-0000-C000-000000000046")]
        private interface IPersistFile
        {
            void GetClassID(out Guid pClassID);
            [PreserveSig] int IsDirty();
            void Load([MarshalAs(UnmanagedType.LPWStr)] string pszFileName, int dwMode);
            void Save([MarshalAs(UnmanagedType.LPWStr)] string pszFileName, [MarshalAs(UnmanagedType.Bool)] bool fRemember);
            void SaveCompleted([MarshalAs(UnmanagedType.LPWStr)] string pszFileName);
            void GetCurFile([MarshalAs(UnmanagedType.LPWStr)] out string ppszFileName);
        }
    }

    /// <summary>The install wizard, dark with Kodi RT purple like the RT look. "Check requirements" only informs.</summary>
    internal sealed class InstallForm : Form
    {
        private readonly TextBox _path, _reqs;
        private readonly CheckBox _menu, _openWith, _desktop;
        private readonly Button _install, _cancel, _browse, _check;
        private readonly Label _status;
        private readonly ProgressBar _bar;
        private readonly ComboBox _colour;
        private readonly PictureBox _preview;
        private readonly Image _logo;      // the program icon, 48 px: the preview shows it in the look's colour
        private readonly PictureBox _icon;
        private readonly bool _keepItem;   // the last item is "keep my current look"
        private static readonly Color Back = Color.FromArgb(0x1a, 0x0b, 0x33);
        private static readonly Color Field = Color.FromArgb(0x2a, 0x11, 0x50);
        private static readonly Color Accent = Color.FromArgb(0x6b, 0x3a, 0xa8);
        private static readonly Color Text1 = Color.FromArgb(0xee, 0xe6, 0xfa);
        private static readonly Color Dim = Color.FromArgb(0x9d, 0x8b, 0xb8);
        private bool _busy;

        private Button MakeButton(string text, int left, int top, int width)
        {
            var b = new Button { Left = left, Top = top, Width = width, Height = 28, Text = text, FlatStyle = FlatStyle.Flat, BackColor = Field, ForeColor = Text1 };
            b.FlatAppearance.BorderColor = Accent;
            return b;
        }

        public InstallForm()
        {
            // an update: Notepad++ RT is installed already (the uninstall entry's folder) - keep its folder and choices
            string existing = Existing.Dir();
            string oldVersion = existing != null ? Existing.Version() : null;
            int saved = Colours.Saved();
            _keepItem = saved < 0 && Colours.HasUserConfig();

            Text = Program.AppName + " " + Info.AppVersion + " (" + Info.Flavor + ") Setup";
            try { using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("setup.icon.ico")) if (s != null) Icon = new Icon(s); } catch { }
            try { using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("setup.logo.ico")) if (s != null) _logo = new Icon(s, 48, 48).ToBitmap(); } catch { }
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false; MinimizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(560, 516);
            BackColor = Back; ForeColor = Text1;
            Font = new Font("Segoe UI", 9f);

            var header = new Panel { Dock = DockStyle.Top, Height = 64, BackColor = Accent };
            string head = existing != null ? "Update " + Program.AppName + " to " + Info.AppVersion : "Install " + Program.AppName + " " + Info.AppVersion;
            var title = new Label { Dock = DockStyle.Fill, ForeColor = Color.White, Font = new Font("Segoe UI", 14f, FontStyle.Bold), TextAlign = ContentAlignment.MiddleLeft, Padding = new Padding(18, 0, 0, 0), Text = head };
            header.Controls.Add(title);
            string subText = existing != null
                ? "installed: " + (oldVersion ?? "an earlier version") + " - same folder and choices as before, your settings stay"
                : "unofficial ARM32 port of Notepad++ by Don Ho - per user, no admin needed";
            var sub = new Label { Left = 18, Top = 72, Width = 524, Height = 18, ForeColor = Dim, Text = subText };

            var lbl = new Label { Left = 18, Top = 98, Width = 524, Height = 18, Text = "Install location:" };
            _path = new TextBox { Left = 18, Top = 118, Width = 430, Text = existing ?? Program.DefaultDir(), BackColor = Field, ForeColor = Text1, BorderStyle = BorderStyle.FixedSingle };
            _browse = MakeButton("Browse...", 458, 115, 84);
            _browse.Click += (s, e) => { using (var d = new FolderBrowserDialog()) { try { d.SelectedPath = _path.Text; } catch { } if (d.ShowDialog(this) == DialogResult.OK) _path.Text = Path.Combine(d.SelectedPath, Program.InstallFolderName); } };
            bool menuOn = existing == null || Uninstaller.Inside(ShellExt.RegisteredDll(), existing);
            bool openWithOn = existing == null || Uninstaller.Inside(FileAssoc.RegisteredExe(), existing);
            bool desktopOn = existing != null && File.Exists(Existing.DesktopLink()) && Uninstaller.Inside(Shortcut.TargetOf(Existing.DesktopLink()), existing);
            _menu = new CheckBox { Left = 18, Top = 152, Width = 524, Text = "Add \"Edit with Notepad++ RT\" to the Explorer context menu", Checked = menuOn };
            _openWith = new CheckBox { Left = 18, Top = 176, Width = 524, Text = "Add Notepad++ RT to \"Open with\" for text and code files (your default apps stay)", Checked = openWithOn };
            _desktop = new CheckBox { Left = 18, Top = 200, Width = 524, Text = "Create a desktop shortcut", Checked = desktopOn };

            // the look: an RT colour (dark) or the classic light look
            var cl = new Label { Left = 18, Top = 238, Width = 60, Height = 18, Text = "Look:" };
            _colour = new ComboBox { Left = 80, Top = 234, Width = 210, DropDownStyle = ComboBoxStyle.DropDownList, DrawMode = DrawMode.OwnerDrawFixed, ItemHeight = 18, BackColor = Field, ForeColor = Text1, FlatStyle = FlatStyle.Flat };
            foreach (var n in Colours.Names) _colour.Items.Add(n);
            if (_keepItem) _colour.Items.Add("Keep my current look");
            _colour.SelectedIndex = _keepItem ? Colours.Names.Length : (saved >= 0 ? saved : 0);
            _colour.DrawItem += DrawColourItem;
            _colour.SelectedIndexChanged += (s, e) => UpdatePreview();
            _preview = new PictureBox { Left = 300, Top = 222, Width = 64, Height = 48, SizeMode = PictureBoxSizeMode.CenterImage };
            _icon = new PictureBox { Left = 370, Top = 222, Width = 48, Height = 48, SizeMode = PictureBoxSizeMode.CenterImage };
            var cn = new Label { Left = 426, Top = 222, Width = 118, Height = 54, ForeColor = Dim, Text = "theme and icons (Preferences > Dark Mode can change it)" };

            var rl = new Label { Left = 18, Top = 280, Width = 524, Height = 18, Text = "Requirements (optional check - installing does not depend on it):" };
            _reqs = new TextBox { Left = 18, Top = 300, Width = 524, Height = 120, Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, BackColor = Field, ForeColor = Text1, BorderStyle = BorderStyle.FixedSingle, Font = new Font("Consolas", 8.5f),
                                  Text = "Press \"Check requirements\" to see whether this PC can run " + Program.AppName + "." };
            _status = new Label { Left = 18, Top = 428, Width = 524, Height = 18, ForeColor = Dim, Text = "" };
            _bar = new ProgressBar { Left = 18, Top = 448, Width = 524, Height = 14, Style = ProgressBarStyle.Marquee, Visible = false, MarqueeAnimationSpeed = 30 };
            _check = MakeButton("Check requirements", 18, 474, 150);
            _install = MakeButton(existing != null ? "Update" : "Install", 380, 474, 84);
            _cancel = MakeButton("Cancel", 468, 474, 74);
            _check.Click += (s, e) => RunCheck();
            _install.Click += OnInstall;
            _cancel.Click += (s, e) => Close();

            Controls.Add(header); Controls.Add(sub);
            Controls.Add(lbl); Controls.Add(_path); Controls.Add(_browse);
            Controls.Add(_menu); Controls.Add(_openWith); Controls.Add(_desktop);
            Controls.Add(cl); Controls.Add(_colour); Controls.Add(_preview); Controls.Add(_icon); Controls.Add(cn);
            Controls.Add(rl); Controls.Add(_reqs);
            Controls.Add(_status); Controls.Add(_bar); Controls.Add(_check); Controls.Add(_install); Controls.Add(_cancel);
            AcceptButton = _install; CancelButton = _cancel;
            FormClosing += (s, e) => { if (_busy && e.CloseReason == CloseReason.UserClosing) e.Cancel = true; };
            UpdatePreview();
        }

        /// <summary>The preset an item stands for (the "keep my current look" item: -1).</summary>
        private int PresetOfItem(int item)
        {
            return item >= 0 && item < Colours.Names.Length ? item : -1;
        }

        private void DrawColourItem(object sender, DrawItemEventArgs e)
        {
            if (e.Index < 0) return;
            bool selected = (e.State & DrawItemState.Selected) != 0 && (e.State & DrawItemState.ComboBoxEdit) == 0;
            using (var bg = new SolidBrush(selected ? Accent : Field)) e.Graphics.FillRectangle(bg, e.Bounds);
            int rgb = e.Index < Colours.Rgb.Length ? Colours.Rgb[e.Index] : 0x808080;
            var sw = new Rectangle(e.Bounds.Left + 4, e.Bounds.Top + 3, 22, e.Bounds.Height - 6);
            using (var b = new SolidBrush(Colours.ColorOf(rgb))) e.Graphics.FillRectangle(b, sw);
            TextRenderer.DrawText(e.Graphics, _colour.Items[e.Index].ToString(), Font, new Point(sw.Right + 8, e.Bounds.Top + 1), Text1);
        }

        private void UpdatePreview()
        {
            var old = _preview.Image;
            int p = PresetOfItem(_colour.SelectedIndex);
            _preview.Image = p >= 0 ? Colours.Preview(p) : null;
            var oldIcon = _icon.Image;
            int ic = p >= 0 ? p : Colours.SavedIconColour();
            _icon.Image = _logo != null && ic >= 0 ? Colours.Tint(_logo, ic) : null;
            if (oldIcon != null) oldIcon.Dispose();
            if (old != null) old.Dispose();
        }

        private void RunCheck()
        {
            _status.Text = "Checking requirements...";
            _check.Enabled = false;
            _bar.Visible = true;
            var t = new Thread(() =>
            {
                List<Req> rep = null; Exception err = null;
                try { rep = Requirements.Check(null); } catch (Exception ex) { err = ex; }
                try
                {
                    BeginInvoke((Action)(() =>
                    {
                        if (!_busy) { _bar.Visible = false; _check.Enabled = true; }
                        if (err != null) { _reqs.Text = "The check failed: " + err.Message; _status.Text = ""; return; }
                        _reqs.Text = Requirements.Format(rep);
                        int code = Requirements.ExitCode(rep);
                        _status.Text = code == 0 ? "Everything needed is present."
                                     : code == 2 ? "This package's programs cannot run on this PC - see above. Installing is still allowed."
                                     : "Something is missing - see above. Installing is still allowed.";
                    }));
                }
                catch { }
            }) { IsBackground = true };
            t.Start();
        }

        private void OnInstall(object sender, EventArgs e)
        {
            string dir = (_path.Text ?? "").Trim();
            if (string.IsNullOrEmpty(dir)) { MessageBox.Show(this, "Choose an install location."); return; }
            string refused = SafeTarget.Problem(dir);
            if (refused != null) { MessageBox.Show(this, refused, "Setup", MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            string busy;
            while ((busy = InUse.Check(dir)) != null)
                if (MessageBox.Show(this, busy + "\n\nClose all its windows, then press Retry.", "Setup", MessageBoxButtons.RetryCancel, MessageBoxIcon.Warning) != DialogResult.Retry) return;
            int item = _colour.SelectedIndex;
            var opt = new Options { Menu = _menu.Checked, OpenWith = _openWith.Checked, Desktop = _desktop.Checked,
                                    Colour = item >= 0 && item < Colours.Names.Length ? item : -1 };
            SetBusy(true);
            var t = new Thread(() =>
            {
                Exception err = null;
                try { Installer.Install(dir, opt, msg => { try { BeginInvoke((Action)(() => _status.Text = msg)); } catch { } }); }
                catch (Exception ex) { err = ex; }
                try { BeginInvoke((Action)(() => Finished(dir, err))); } catch { }
            }) { IsBackground = true };
            t.Start();
        }

        private void Finished(string dir, Exception err)
        {
            SetBusy(false);
            if (err != null)
            {
                MessageBox.Show(this, "Install failed:\n\n" + err.Message, "Setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return;
            }
            if (MessageBox.Show(this, Program.AppName + " was installed.\n\nOpen Notepad++ RT now?", "Setup",
                MessageBoxButtons.YesNo, MessageBoxIcon.Information) == DialogResult.Yes)
                try { Process.Start(Path.Combine(dir, Program.ExeName)); } catch { }
            Close();
        }

        private void SetBusy(bool busy)
        {
            _busy = busy;
            _install.Enabled = _cancel.Enabled = _browse.Enabled = _path.Enabled = _check.Enabled = !busy;
            _menu.Enabled = _openWith.Enabled = _desktop.Enabled = _colour.Enabled = !busy;
            _bar.Visible = busy;
        }
    }
}
