# Notepad++ RT branding: the program icon and the file type icons in every RT colour, for NppRT-icons.dll (a
# resource-only DLL next to notepad++.exe, linked by build-icons.py).
#   python -I make-icon-sets.py <Notepad++ tree> <out folder>
# Program icon: upstream's PowerEditor/src/icons/npp.ico. Its green shades (hue 55-175, saturation 0.2 and more: the
# chameleon and the grass) take the colour's hue and their saturation times the colour's, keeping their lightness; the
# page, its blue lines, the text and the yellow pencil stay. Colour 8, Classic, is the original.
# File type icons (filetypes.py): drawn by fileicons.exe (GDI+, built here for this machine): a page with pale blue
# ruled lines, a band in the colour at its foot (the grass of Notepad++'s icon), the type's label, and the chameleon
# cut from npp.ico, tinted the same way. Its page-coloured pixels are made transparent, so the new page shows through
# (the eye whites look the same on it).
# Colours: make-themes.py's ACCENTS (Notepad++ RT's tones 8..15, in this order), then Classic.
# Resource ids: (colour + 1) * 100 + n, n = the type's number in filetypes.py, 99 = the program icon. The same numbers
# are used by Setup, NppShellRT.dll and Notepad++ RT (NppRtIcons.cpp).
import colorsys, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'build'))
import icotool
import filetypes

tree, out = sys.argv[1], sys.argv[2]
SIZES = [16, 20, 24, 32, 40, 48, 64, 128]   # file type icons; 256 px tripled NppRT-icons.dll (the program icon keeps it),
# 96 px is scaled from 128 well enough

src = open(os.path.join(HERE, 'make-themes.py'), encoding='utf-8').read()
ACCENTS = [(n, int(v, 16)) for n, v in re.findall(r"\('(\w+)',\s*'[^']*',\s*0x([0-9a-fA-F]{6})\)", src)]
if len(ACCENTS) != 8:
    sys.exit('make-themes.py: expected 8 ACCENTS, found %d' % len(ACCENTS))


def hsl(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    return h * 360, s, l


def rgb_of(h, s, l):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return int(r * 255 + 0.5), int(g * 255 + 0.5), int(b * 255 + 0.5)


def is_green(h, s):
    return 55 <= h <= 175 and s >= 0.2


def tinter(accent):
    if accent is None:
        return lambda rgba: rgba
    ah, asat, _ = hsl((accent >> 16) & 255, (accent >> 8) & 255, accent & 255)
    memo = {}

    def tint(rgba):
        o = bytearray(rgba)
        for p in range(0, len(o), 4):
            if o[p + 3] == 0:
                continue
            key = bytes(o[p:p + 3])
            v = memo.get(key)
            if v is None:
                h, s, l = hsl(*key)
                v = bytes(rgb_of(ah, s * asat, l)) if is_green(h, s) else key
                memo[key] = v
            o[p:p + 3] = v
        return bytes(o)
    return tint


# upstream's icon: one image per size, the 32-bit one where the file has an 8-bit one too
ico = os.path.join(tree, 'PowerEditor', 'src', 'icons', 'npp.ico')
best = {}
for im in icotool.read_ico(ico):
    k = (im['w'], im['h'])
    if k not in best or im['bpp'] > best[k]['bpp']:
        best[k] = im
app = sorted(best.values(), key=lambda im: im['w'])
big = app[-1]
W = big['w']
if W != 256:
    sys.exit('npp.ico has no 256 px image')
px = big['rgba']


def at(x, y):
    i = (y * W + x) * 4
    return px[i], px[i + 1], px[i + 2], px[i + 3]


# Classic's band: the average green of the grass at the foot of the page
gs = [at(x, y)[:3] for y in range(196, 240) for x in range(40, 190) if is_green(*hsl(*at(x, y)[:3])[:2]) and at(x, y)[3] > 200]
CLASSIC = tuple(sum(c[i] for c in gs) // max(1, len(gs)) for i in range(3))
CLASSIC = (CLASSIC[0] << 16) | (CLASSIC[1] << 8) | CLASSIC[2]
COLOURS = [(n, a, a) for n, a in ACCENTS] + [('Classic', None, CLASSIC)]   # name, tint (None: as it is), band colour

# the chameleon, from upstream's About picture (icons/standard/about/chameleon.ico: on a transparent background, with
# a drawn page and "Notepad++" around it): long straight dark runs (the page's edges, the letters' stems) go, then the
# shape connected to the green is kept, and the white areas it encloses (the eyes) are filled back in
cim = max(icotool.read_ico(os.path.join(tree, 'PowerEditor', 'src', 'icons', 'standard', 'about', 'chameleon.ico')),
          key=lambda im: im['w'])
CW, CH, cpx = cim['w'], cim['h'], cim['rgba']
info = []
for i in range(CW * CH):
    r, g, b, a = cpx[i * 4:i * 4 + 4]
    h, s_, l = hsl(r, g, b)
    info.append((a, h, s_, l))
dark = [a > 24 and l < 0.45 for a, h, s_, l in info]   # anti-aliased lines are part transparent
cut = [False] * (CW * CH)
for x in range(CW):   # vertical dark runs of 20 px and more
    y = 0
    while y < CH:
        if dark[y * CW + x]:
            y2 = y
            while y2 < CH and dark[y2 * CW + x]:
                y2 += 1
            if y2 - y >= 20:
                for yy in range(y, y2):
                    cut[yy * CW + x] = True
            y = y2
        else:
            y += 1
for y in range(CH):   # and horizontal ones of 60 px and more (the page's top and foot; the pencil is shorter)
    x = 0
    while x < CW:
        if dark[y * CW + x]:
            x2 = x
            while x2 < CW and dark[y * CW + x2]:
                x2 += 1
            if x2 - x >= 60:
                for xx in range(x, x2):
                    cut[y * CW + xx] = True
            x = x2
        else:
            x += 1
solid = [a > 40 and not (s_ < 0.2 and l > 0.85) and not cut[i] for i, (a, h, s_, l) in enumerate(info)]
seen = [False] * (CW * CH)
todo = [i for i, (a, h, s_, l) in enumerate(info) if a > 128 and is_green(h, s_)]
for i in todo:
    seen[i] = True
while todo:   # the shape connected to the green
    i = todo.pop()
    x, y = i % CW, i // CW
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        xx, yy = x + dx, y + dy
        if 0 <= xx < CW and 0 <= yy < CH:
            j = yy * CW + xx
            if not seen[j] and solid[j]:
                seen[j] = True
                todo.append(j)
keep = seen
out_side = [False] * (CW * CH)
todo = [i for i in range(CW * CH) if (i % CW in (0, CW - 1) or i // CW in (0, CH - 1)) and not keep[i]]
for i in todo:
    out_side[i] = True
while todo:   # everything not enclosed by the shape
    i = todo.pop()
    x, y = i % CW, i // CW
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        xx, yy = x + dx, y + dy
        if 0 <= xx < CW and 0 <= yy < CH:
            j = yy * CW + xx
            if not out_side[j] and not keep[j]:
                out_side[j] = True
                todo.append(j)
keep = [k or not o for k, o in zip(keep, out_side)]
grow = list(keep)   # one more pixel all round: the soft edge of the outline
for i in range(CW * CH):
    if keep[i]:
        continue
    x, y = i % CW, i // CW
    if any(0 <= x + dx < CW and 0 <= y + dy < CH and keep[(y + dy) * CW + x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
        grow[i] = info[i][0] > 0
idx = [i for i in range(CW * CH) if grow[i]]
x0, x1 = min(i % CW for i in idx), max(i % CW for i in idx) + 1
y0, y1 = min(i // CW for i in idx), max(i // CW for i in idx) + 1
badge = bytearray()
for y in range(y0, y1):
    for x in range(x0, x1):
        i = y * CW + x
        r, g, b, a = cpx[i * 4:i * 4 + 4]
        badge += bytes((r, g, b, a if grow[i] else 0))
bw, bh = x1 - x0, y1 - y0

os.makedirs(out, exist_ok=True)
for d in ('badges', 'raw'):
    os.makedirs(os.path.join(out, d), exist_ok=True)

# fileicons.exe, for this machine
import build as B
tool = os.path.join(out, 'fileicons.exe')
cpp = os.path.join(HERE, 'fileicons.cpp')
if not os.path.exists(tool) or os.path.getmtime(tool) < os.path.getmtime(cpp):
    obj = os.path.join(out, 'fileicons.obj')
    subprocess.run([os.path.join(B.RT, 'bin', 'clang-cl.exe'), '--target=' + B.TRIPLE['x64'], '-vctoolsdir', B.VC,
                    '-winsdkdir', B.SDK, '-winsdkversion', B.SDKINC, '/nologo', '/MT', '/O2', '/EHsc', '/std:c++17',
                    '/utf-8', '-W3', '-Wno-deprecated-declarations', '-DUNICODE', '-D_UNICODE', '/c', cpp, '/Fo' + obj],
                   check=True)
    lib = [os.path.join(B.VC, 'lib', 'x64'), os.path.join(B.SDK, 'Lib', B.SDKLIB['x64'], 'ucrt', 'x64'),
           os.path.join(B.SDK, 'Lib', B.SDKLIB['x64'], 'um', 'x64')]
    subprocess.run([os.path.join(B.RT, 'bin', 'lld-link.exe'), '/nologo', '/MACHINE:X64', '/SUBSYSTEM:CONSOLE',
                    '/OUT:' + tool] + ['/LIBPATH:' + x for x in lib] + [obj, 'gdiplus.lib', 'kernel32.lib', 'user32.lib'],
                   check=True)

jobs, packs = [], []
for c, (name, accent, band) in enumerate(COLOURS):
    tint = tinter(accent)
    bp = os.path.join(out, 'badges', '%d.png' % c)
    icotool.write_png(bp, bw, bh, tint(bytes(badge)))
    for n, label, _ in filetypes.TYPES:
        raws = []
        for s in SIZES:
            r = os.path.join(out, 'raw', '%d-%d-%d.raw' % (c, n, s))
            jobs.append('\t'.join((r, str(s), label or '-', '%06x' % band, bp)))
            raws.append((s, r))
        packs.append((c, n, raws))
jf = os.path.join(out, 'jobs.txt')
with open(jf, 'w', encoding='utf-8') as f:
    f.write('\n'.join(jobs) + '\n')
subprocess.run([tool, jf], check=True)

lines = ['// NppRT-icons.dll: Notepad++ RT\'s program and file type icons in every RT colour (made by',
         '// npp-rt/branding/make-icon-sets.py). id = (colour + 1) * 100 + n: n = a type of filetypes.py, 99 = the',
         '// program icon. Colours: ' + ', '.join('%d %s' % (c, n) for c, (n, _, _) in enumerate(COLOURS)),
         '1 VERSIONINFO',
         'FILEVERSION 8,9,9,1',
         'PRODUCTVERSION 8,9,9,1',
         'FILEFLAGSMASK 0x3f',
         'FILEOS 0x40004',
         'FILETYPE 2',
         'BEGIN',
         '  BLOCK "StringFileInfo"',
         '  BEGIN',
         '    BLOCK "040904B0"',
         '    BEGIN',
         '      VALUE "FileDescription", "Notepad++ RT icons"',
         '      VALUE "FileVersion", "8.9.9.1"',
         '      VALUE "InternalName", "NppRT-icons"',
         '      VALUE "OriginalFilename", "NppRT-icons.dll"',
         '      VALUE "ProductName", "Notepad++ RT"',
         '      VALUE "ProductVersion", "8.9.9.1"',
         '      VALUE "LegalCopyright", "GPL-3.0-or-later, from Notepad++ by Don Ho"',
         '    END',
         '  END',
         '  BLOCK "VarFileInfo"',
         '  BEGIN',
         '    VALUE "Translation", 0x409, 1200',
         '  END',
         'END',
         '']
for c, (name, accent, band) in enumerate(COLOURS):
    folder = os.path.join(out, '%d-%s' % (c, name.lower()))
    os.makedirs(folder, exist_ok=True)
    tint = tinter(accent)
    p = os.path.join(folder, 'npp.ico')
    icotool.write_ico(p, [(im['w'], im['h'], tint(im['rgba'])) for im in app], png_min=24)
    lines.append('%d ICON "%s"' % ((c + 1) * 100 + filetypes.APP, p.replace('\\', '/')))
for c, n, raws in packs:
    folder = os.path.join(out, '%d-%s' % (c, COLOURS[c][0].lower()))
    imgs = [(s, s, open(r, 'rb').read()) for s, r in raws]
    p = os.path.join(folder, 'type%d.ico' % n)
    icotool.write_ico(p, imgs, png_min=20)
    lines.append('%d ICON "%s"' % ((c + 1) * 100 + n, p.replace('\\', '/')))
# notepad++.exe's own icon and the Setup's: the purple one (the default look), kept in the tree like NppRtTones.h
purple = open(os.path.join(out, '0-%s' % COLOURS[0][0].lower(), 'npp.ico'), 'rb').read()
own = os.path.join(tree, 'PowerEditor', 'src', 'icons', 'npp-rt.ico')
if not os.path.exists(own) or open(own, 'rb').read() != purple:
    open(own, 'wb').write(purple)
    print('wrote', own)
with open(os.path.join(out, 'icons.rc'), 'w', encoding='utf-8', newline='\r\n') as f:
    f.write('\n'.join(lines) + '\n')
total = sum(os.path.getsize(os.path.join(dp, fn)) for dp, _, fns in os.walk(out) for fn in fns if fn.endswith('.ico'))
print('%d colours, %d icons each (+ the program icon), classic band #%06x, %.1f MB of icons -> %s' % (
    len(COLOURS), len(filetypes.TYPES), CLASSIC, total / 1e6, os.path.join(out, 'icons.rc')))
