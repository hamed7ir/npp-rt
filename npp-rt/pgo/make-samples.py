# Notepad++ RT: makes the sample files of the PGO trainer (pgo-samples, next to npp-trainer.exe in the PGO kit).
#   python -I npp-rt\pgo\make-samples.py <out folder>
#  lexilla\<language>\...  Lexilla's own test examples (every lexer's constructs), without the .styled/.folded results
#  funclist\<language>.<ext>  Notepad++'s function list unit tests (the parsers of functionList\*.xml)
#  misc\  real sources of the tree: C++ (Notepad_plus.cpp is what the trainer's search tour works on), XML, NSIS, RC,
#         Python, Markdown
#  enc\   text in many encodings and code pages (detection with uchardet, reinterpreting, converting)
# The trainer generates the big files (log, JSON, long lines, one big C++ file) itself.
import os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.normpath(os.path.join(HERE, '..', '..'))
out = os.path.abspath(sys.argv[1])

# function list unit tests have no extension: the one Notepad++ knows the language by
FL_EXT = {'ada': 'adb', 'asm': 'asm', 'autoit': 'au3', 'bash': 'sh', 'batch': 'bat', 'c': 'c', 'cpp': 'cpp', 'cs': 'cs',
          'css': 'css', 'd': 'd', 'fortran': 'f90', 'fortran77': 'f', 'gdscript': 'gd', 'haskell': 'hs', 'hollywood': 'hws',
          'ini': 'ini', 'inno': 'iss', 'java': 'java', 'javascript': 'js', 'latex': 'tex', 'lua': 'lua', 'makefile': 'mak',
          'nim': 'nim', 'nsis': 'nsi', 'pascal': 'pas', 'perl': 'pl', 'php': 'php', 'powershell': 'ps1', 'python': 'py',
          'raku': 'raku', 'ruby': 'rb', 'rust': 'rs', 'sas': 'sas', 'sql': 'sql', 'tex': 'tex', 'toml': 'toml',
          'typescript': 'ts', 'vb': 'vb', 'vhdl': 'vhd', 'xml': 'xml', 'udl-NppExec': 'txt', 'udl-regexGlobalTest': 'txt'}

MISC = ['PowerEditor/src/Notepad_plus.cpp', 'PowerEditor/src/NppBigSwitch.cpp',
        'PowerEditor/src/ScintillaComponent/ScintillaEditView.cpp', 'PowerEditor/src/Parameters.h',
        'scintilla/src/Editor.cxx', 'PowerEditor/src/langs.model.xml', 'PowerEditor/src/stylers.model.xml',
        'PowerEditor/installer/nppSetup.nsi', 'PowerEditor/src/Notepad_plus.rc', 'PowerEditor/visual.net/notepadPlus.vcxproj',
        'lexilla/scripts/LexillaData.py', 'lexilla/scripts/LexillaGen.py', 'README.md',
        'PowerEditor/Test/FunctionList/unitTestLauncher.ps1', 'PowerEditor/src/NppLibsVersionH-generator.bat']

# short sentences of my own in many scripts, each file in a code page that holds it (repeated: enough for uchardet)
TEXTS = {
    'german-cp1252.txt': ('cp1252', 'Größere Äpfel schmecken süß. Die Straße führt über die Brücke zum Fluss.'),
    'french-cp1252.txt': ('cp1252', "Le garçon a mangé des crêpes à la crème près de l'église, où était-il ?"),
    'polish-cp1250.txt': ('cp1250', 'Zażółć gęślą jaźń. Mała łódź płynie po rzece, a ryby śpią pod wodą.'),
    'polish-iso8859-2.txt': ('iso8859_2', 'Zażółć gęślą jaźń. Mała łódź płynie po rzece, a ryby śpią pod wodą.'),
    'russian-cp1251.txt': ('cp1251', 'Быстрая коричневая лиса прыгает через ленивую собаку. Привет, мир!'),
    'russian-koi8r.txt': ('koi8_r', 'Быстрая коричневая лиса прыгает через ленивую собаку. Привет, мир!'),
    'greek-cp1253.txt': ('cp1253', 'Γεια σου κόσμε. Η γρήγορη καφέ αλεπού πηδά πάνω από τον τεμπέλη σκύλο.'),
    'greek-iso8859-7.txt': ('iso8859_7', 'Γεια σου κόσμε. Η γρήγορη καφέ αλεπού πηδά πάνω από τον τεμπέλη σκύλο.'),
    'turkish-cp1254.txt': ('cp1254', 'Çok güzel bir gün. Işık ağaçların arasından süzülüyor, kuşlar şarkı söylüyor.'),
    'hebrew-cp1255.txt': ('cp1255', 'שלום עולם. זהו טקסט קצר לבדיקה של קידוד התווים.'),
    'arabic-cp1256.txt': ('cp1256', 'مرحبا بالعالم. هذا نص قصير لاختبار ترميز الأحرف.'),
    'thai-cp874.txt': ('cp874', 'สวัสดีชาวโลก นี่คือข้อความสั้นสำหรับทดสอบการเข้ารหัส'),
    'japanese-shiftjis.txt': ('shift_jis', 'こんにちは世界。これは文字コードを確かめるための短い文章です。'),
    'chinese-gb2312.txt': ('gb2312', '你好，世界。这是一段用来检查字符编码的简短文字。'),
    'chinese-big5.txt': ('big5', '你好，世界。這是一段用來檢查字元編碼的簡短文字。'),
    'korean-euckr.txt': ('euc_kr', '안녕하세요 세계. 이것은 문자 인코딩을 확인하기 위한 짧은 문장입니다.'),
    'oem-cp437.txt': ('cp437', '┌──────────┐ │ a box    │ └──────────┘ ░▒▓ ½ ¼ ÷ ±'),
}


def put(rel, data):
    p = os.path.join(out, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(data)


n = 0
ex = os.path.join(TREE, 'lexilla', 'test', 'examples')
for d, _, files in os.walk(ex):
    for f in sorted(files):
        if f.endswith(('.styled', '.folded')) or f == 'SciTE.properties' or f.startswith('.'):
            continue
        src = os.path.join(d, f)
        if os.path.getsize(src) > 300000:
            continue
        put(os.path.join('lexilla', os.path.relpath(src, ex)), open(src, 'rb').read())
        n += 1
print('lexilla', n)

n = 0
fl = os.path.join(TREE, 'PowerEditor', 'Test', 'FunctionList')
for d, _, files in os.walk(fl):
    for f in files:
        if f.lower() != 'unittest':
            continue
        rel = os.path.relpath(d, fl).replace('\\', '/').split('/')
        ext = FL_EXT.get(rel[0])
        if not ext:
            print('no extension for', rel)
            continue
        put(os.path.join('funclist', '-'.join(rel) + '.' + ext), open(os.path.join(d, f), 'rb').read())
        n += 1
print('funclist', n)

for rel in MISC:
    src = os.path.join(TREE, rel)
    put(os.path.join('misc', os.path.basename(rel)), open(src, 'rb').read())
print('misc', len(MISC))

mixed = []
for name, (cp, text) in sorted(TEXTS.items()):
    body = '\r\n'.join('%d. %s' % (i + 1, text) for i in range(24)) + '\r\n'
    put(os.path.join('enc', name), body.encode(cp, errors='replace'))
    mixed.append(text)
uni = '\r\n'.join(mixed + ['emoji 😀 ☺ ☃ ∑ ∞ ≠ — “quotes” ‘single’ …']) + '\r\n'
put(os.path.join('enc', 'mixed-utf8.txt'), uni.encode('utf-8'))
put(os.path.join('enc', 'mixed-utf8-bom.txt'), b'\xef\xbb\xbf' + uni.encode('utf-8'))
put(os.path.join('enc', 'mixed-utf16le-bom.txt'), b'\xff\xfe' + uni.encode('utf-16-le'))
put(os.path.join('enc', 'mixed-utf16be-bom.txt'), b'\xfe\xff' + uni.encode('utf-16-be'))
ascii_text = ''.join('line %d of a plain text file without a byte order mark\r\n' % i for i in range(60))
put(os.path.join('enc', 'plain-utf16le-nobom.txt'), ascii_text.encode('utf-16-le'))
eol = b''.join([b'unix line\n', b'windows line\r\n', b'old mac line\r'] * 40)
put(os.path.join('enc', 'mixed-eol.txt'), eol)
print('enc', len(TEXTS) + 6)

total = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(out) for f in fs)
print('%s: %.1f MB' % (out, total / 1048576))
