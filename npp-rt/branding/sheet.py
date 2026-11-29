# A preview sheet of NppRT-icons' sets (make-icon-sets.py output): per colour the program icon and some file type
# icons at 48 px, then 16 and 32 px, then 256 px samples. Dark and light halves, as Explorer can show them.
#   python -I sheet.py <icons-gen folder> <out.png>
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import icotool
import filetypes

gen, outp = sys.argv[1], sys.argv[2]
folders = sorted([d for d in os.listdir(gen) if d[:1].isdigit() and os.path.isdir(os.path.join(gen, d))],
                 key=lambda d: int(d.split('-')[0]))
SHOW = [99, 1, 2, 3, 5, 6, 8, 10, 12, 14, 16, 18, 24, 35, 50]


def img(folder, n, size):
    name = 'npp.ico' if n == 99 else 'type%d.ico' % n
    ims = icotool.read_ico(os.path.join(gen, folder, name))
    return next((im for im in ims if im['w'] == size), max(ims, key=lambda im: im['w']))


cell, pad = 56, 8
W = pad + len(SHOW) * cell * 2 + pad
H = pad + len(folders) * cell + 2 * (32 + pad) + 256 + 3 * pad
canvas = bytearray(W * H * 4)


def fill(x0, y0, x1, y1, c):
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = (y * W + x) * 4
            canvas[i:i + 4] = bytes((c >> 16 & 255, c >> 8 & 255, c & 255, 255))


def put(im, x0, y0):
    w, h, px = im['w'], im['h'], im['rgba']
    for y in range(h):
        for x in range(w):
            j = (y * w + x) * 4
            a = px[j + 3] / 255.0
            if a == 0:
                continue
            i = ((y0 + y) * W + x0 + x) * 4
            for k in range(3):
                canvas[i + k] = int(px[j + k] * a + canvas[i + k] * (1 - a) + 0.5)
            canvas[i + 3] = 255


fill(0, 0, W // 2, H, 0x1e1e1e)
fill(W // 2, 0, W, H, 0xf3f3f3)
y = pad
for f in folders:
    for half in (0, 1):
        for k, n in enumerate(SHOW):
            put(img(f, n, 48), half * (W // 2) + pad + k * cell + 4, y + 4)
    y += cell
for size in (16, 32):
    for half in (0, 1):
        x = half * (W // 2) + pad
        for f in folders:
            for n in ((99, 1, 6) if size == 32 else (99, 1, 6, 50)):
                put(img(f, n, size), x, y)
                x += size + (2 if size == 32 else 6)
    y += 32 + pad
y += pad
x = pad
for f, n in ((folders[0], 99), (folders[0], 1), (folders[1], 6), (folders[-1], 14), (folders[-1], 99)):
    put(img(f, n, 256), x, y)
    x += 256 + pad
    if x + 256 > W:
        break
icotool.write_png(outp, W, H, bytes(canvas))
print(outp, W, H)
