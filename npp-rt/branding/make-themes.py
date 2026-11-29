# Notepad++ RT: makes the RT colour sets, the same ones 7-Zip RT uses (Kodi RT purple first; the other accents
# shift the whole dark palette to their hue, with 7-Zip RT's lightness/saturation steps).
#   python -I npp-rt\branding\make-themes.py <source root>
# writes
#   PowerEditor\src\NppRtTones.h          the RT tones for Notepad++'s dark mode (Preferences > Dark Mode > RT colour)
#   npp-rt\themes\RT <Name>.xml            an editor theme per accent, made from upstream's DarkModeDefault.xml
import colorsys, os, re, sys

root = sys.argv[1]
ACCENTS = [('Purple', 'Kodi RT purple', 0xa24bff), ('Blue', 'Blue', 0x3d8bff), ('Teal', 'Teal', 0x22c7b8),
           ('Green', 'Green', 0x3ccf6e), ('Orange', 'Orange', 0xff8a2b), ('Red', 'Red', 0xff4d5e),
           ('Pink', 'Pink', 0xff5fb7), ('Gray', 'Gray', 0x9aa0a6)]


def hsl(h, s, l):
    s = min(max(s, 0), 1)
    l = min(max(l, 0), 1)
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360.0, l, s)
    return (int(r * 255 + .5) << 16) | (int(g * 255 + .5) << 8) | int(b * 255 + .5)


def to_hsl(c):
    r, g, b = ((c >> 16) & 255) / 255.0, ((c >> 8) & 255) / 255.0, (c & 255) / 255.0
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360, s, l


def palette(accent):
    h, s, l = to_hsl(accent)
    k = s
    p = {
        'window': hsl(h, .645 * k, .122), 'list': hsl(h, .722 * k, .071), 'control': hsl(h, .649 * k, .190),
        'header': hsl(h, .778 * k, .141), 'border': hsl(h, .755 * k, .304), 'text': hsl(h, .667 * k, .941),
        'texthead': hsl(h, 1.0 * k, .906), 'textdim': hsl(h, .237 * k, .578),
        'accent': hsl(h, s, min(max(l, .50), .75)), 'select': hsl(h, .487 * k, .443),
        'selectdim': hsl(h, .478 * k, .263), 'buttonoff': hsl(h, .600 * k, .157),
    }
    if accent == 0xa24bff:   # Kodi RT's hand-picked purple palette (7-Zip RT keeps it as it is)
        p.update(window=0x1a0b33, list=0x12051f, control=0x2a1150, header=0x1d0840, border=0x4a1388, text=0xeee6fa,
                 texthead=0xe3cfff, textdim=0x8f7aad, accent=0xa24bff, select=0x6b3aa8, selectdim=0x3d2363,
                 buttonoff=0x221040)
    # the extra shades Notepad++ needs
    p['darkertext'] = hsl(h, .40 * k, .80)
    p['link'] = hsl(h, max(s, .0) * 1.0, .78)
    p['disablededge'] = hsl(h, .60 * k, .22)
    p['editor'] = p['window']                    # editor background
    p['editor2'] = hsl(h, .60 * k, .095)         # upstream's 2A2A2A / 2F2F2F shades
    p['curline'] = hsl(h, .55 * k, .175)
    p['margin'] = p['list']
    p['fold'] = hsl(h, .60 * k, .09)
    p['guide'] = hsl(h, .45 * k, .30)
    return p


def hx(c):
    return '%06X' % c


def cpp():
    out = ['// NppRtTones.h - made by npp-rt\\branding\\make-themes.py (do not edit by hand)',
           '// Notepad++ RT: the RT colour tones (7-Zip RT / Kodi RT palette). colorTone values 8..15 in config.xml.',
           '#pragma once', '#include <windows.h>', '', 'namespace NppRtTones', '{',
           '\tstruct Tone { const wchar_t* name; const wchar_t* themeFile; COLORREF accent;',
           '\t\tCOLORREF background, softerBackground, hotBackground, pureBackground, errorBackground, text, darkerText,',
           '\t\t\tdisabledText, linkText, edge, hotEdge, disabledEdge; };',
           '\tconstexpr int firstTone = 8;', '\tconstexpr int count = %d;' % len(ACCENTS),
           '#define RT_BGR(x) static_cast<COLORREF>((((x) & 0xFF) << 16) | ((x) & 0xFF00) | (((x) >> 16) & 0xFF))',
           '\tconstexpr Tone tones[count] = {']
    for name, label, acc in ACCENTS:
        p = palette(acc)
        vals = [p['header'], p['control'], p['border'], p['window'], 0xb00000, p['text'], p['darkertext'],
                p['textdim'], p['link'], p['border'], p['accent'], p['disablededge']]
        out.append('\t\t{ L"%s", L"RT %s.xml", RT_BGR(0x%06X), %s },' %
                   (label, name, p['accent'], ', '.join('RT_BGR(0x%06X)' % v for v in vals)))
    out += ['\t};', '#undef RT_BGR', '}', '']
    return '\r\n'.join(out)


def theme(tpl, name, acc):
    p = palette(acc)
    rep = {'3F3F3F': p['editor'], '2A2A2A': p['editor2'], '2F2F2F': p['editor2'], '101010': p['curline'],
           '0C0C0C': p['margin'], '585858': p['select'], '181818': p['fold'], '4F5F5F': p['guide']}
    s = tpl
    s = re.sub(r'bgColor="(3F3F3F|2A2A2A|2F2F2F|0C0C0C|181818)"', lambda m: 'bgColor="%s"' % hx(rep[m.group(1)]), s)
    def glob_style(sname, attrs):
        nonlocal s
        pat = re.compile(r'(<WidgetStyle name="%s"[^>]*>)' % re.escape(sname))
        m = pat.search(s)
        if not m:
            return
        tag = m.group(1)
        for k, v in attrs.items():
            tag = re.sub(r'%s="[0-9A-Fa-f]*"' % k, '%s="%s"' % (k, hx(v)), tag)
        s = s[:m.start()] + tag + s[m.end():]
    glob_style('Current line background colour', {'bgColor': p['curline']})
    glob_style('Selected text colour', {'bgColor': p['select']})
    glob_style('Caret colour', {'fgColor': p['accent']})
    glob_style('Edge colour', {'fgColor': p['guide']})
    glob_style('Indent guideline style', {'fgColor': p['guide']})
    glob_style('Line number margin', {'fgColor': p['textdim'], 'bgColor': p['margin']})
    glob_style('Bookmark margin', {'bgColor': p['margin']})
    glob_style('Change History margin', {'bgColor': p['margin']})
    glob_style('Fold', {'fgColor': p['textdim'], 'bgColor': p['curline']})
    glob_style('Fold active', {'fgColor': p['accent']})
    glob_style('Fold margin', {'fgColor': p['fold'], 'bgColor': p['fold']})
    glob_style('Active tab focused indicator', {'fgColor': p['accent']})
    glob_style('Active tab unfocused indicator', {'fgColor': p['select']})
    glob_style('Active tab text', {'fgColor': p['text']})
    glob_style('Inactive tabs', {'fgColor': p['textdim'], 'bgColor': p['control']})
    glob_style('URL hovered', {'fgColor': p['link']})
    s = re.sub(r'<NotepadPlus[^>]*>', lambda m: m.group(0) + '\n    <!-- Notepad++ RT: "RT %s" = upstream\'s DarkModeDefault '
               'with the RT %s palette (npp-rt\\branding\\make-themes.py) -->' % (name, name.lower()), s, count=1)
    return s


tpl = open(os.path.join(root, 'PowerEditor', 'installer', 'themes', 'DarkModeDefault.xml'), encoding='utf-8').read()
os.makedirs(os.path.join(root, 'npp-rt', 'themes'), exist_ok=True)
for name, label, acc in ACCENTS:
    with open(os.path.join(root, 'npp-rt', 'themes', 'RT %s.xml' % name), 'w', encoding='utf-8', newline='') as f:
        f.write(theme(tpl, name, acc))
open(os.path.join(root, 'PowerEditor', 'src', 'NppRtTones.h'), 'w', encoding='utf-8', newline='').write(cpp())
for name, label, acc in ACCENTS:
    p = palette(acc)
    print('%-7s accent %s editor %s select %s text %s' % (name, hx(p['accent']), hx(p['editor']), hx(p['select']), hx(p['text'])))
