# Notepad++ RT: the file type icons of NppRT-icons.dll and the types they stand for.
# make-icon-sets.py draws one icon per entry; installer\make-setup-cs.py points each "Open with" type (Notepad++RT.<ext>)
# at its icon. Resource id of icon n in colour c: (c + 1) * 100 + n (99 = the program icon). Keep the numbers: Setup
# and Notepad++ RT find icons by them, and the registry of installed copies holds them.
# Every extension Setup offers in "Open with" must be here (make-setup-cs.py checks it).

TYPES = [
    (1, 'TXT', 'txt nfo diz srt vtt'),
    (2, 'LOG', 'log'),
    (3, 'INI', 'ini inf cfg conf config properties toml editorconfig gitignore gitattributes'),
    (4, 'REG', 'reg'),
    (5, 'XML', 'xml xsd xsl xslt xaml manifest csproj vcxproj vbproj props targets filters'),
    (6, 'JSON', 'json jsonc'),
    (7, 'YML', 'yml yaml'),
    (8, 'MD', 'md markdown'),
    (9, 'CSV', 'csv tsv'),
    (10, 'HTML', 'html htm xhtml'),
    (11, 'CSS', 'css scss less'),
    (12, 'JS', 'js mjs cjs jsx'),
    (13, 'TS', 'ts tsx'),
    (14, 'PY', 'py pyw'),
    (15, 'C', 'c'),
    (16, 'C++', 'cc cpp cxx inl'),
    (17, 'H', 'h hh hpp hxx'),
    (18, 'C#', 'cs'),
    (19, 'JAVA', 'java'),
    (20, 'KT', 'kt kts'),
    (21, 'VB', 'vb vbs'),
    (22, 'SH', 'sh bash'),
    (23, 'BAT', 'bat cmd'),
    (24, 'PS1', 'ps1 psm1 psd1'),
    (25, 'SQL', 'sql'),
    (26, 'PHP', 'php'),
    (27, 'RB', 'rb'),
    (28, 'PL', 'pl pm'),
    (29, 'LUA', 'lua'),
    (30, 'GO', 'go'),
    (31, 'RS', 'rs'),
    (32, 'SWIFT', 'swift'),
    (33, 'ASM', 'asm s'),
    (34, 'MAK', 'mak cmake gradle'),
    (35, 'DIFF', 'patch diff'),
    (36, 'TEX', 'tex'),
    (37, 'RC', 'rc def'),
    (38, 'ISS', 'iss'),
    (39, 'NSI', 'nsi nsh'),
    (40, 'SLN', 'sln'),
    (50, '', ''),   # a page with no label: any other type (Notepad++ RT's own "Notepad++RT_file")
]

GENERIC = 50
APP = 99


def icon_of(ext):
    """the icon number for an extension (without the dot), GENERIC when it has none of its own"""
    e = ext.lower().lstrip('.')
    for n, _, exts in TYPES:
        if e in exts.split():
            return n
    return GENERIC
