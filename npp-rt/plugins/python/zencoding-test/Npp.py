# Notepad++ RT: a stand-in for PythonScript 3's Npp module with only what Zen Coding - Python uses, to test the
# Python 3 port on a PC. Like Scintilla, the document is UTF-8 bytes and positions count bytes; text comes
# back as str (PythonScript 3), getCharAt gives a signed byte.


class _Enum:
    def __init__(self, **kw):
        self.__dict__.update(kw)


LANGTYPE = _Enum(TXT=0, HTML=8, XML=9, CSS=20)
SCINTILLANOTIFICATION = _Enum(CHARADDED=2001, AUTOCSELECTION=2022, AUTOCCANCELLED=2025, AUTOCCHARDELETED=2026)


class Editor:
    def __init__(self):
        self.load('')

    # --- test helpers: CARET marks the caret, SEL_A ... SEL_B a selection (anchor at SEL_A, caret at SEL_B);
    # not '|' or '[', which are Zen Coding syntax (filters, attributes) -----------------------------------------
    CARET, SEL_A, SEL_B = '‸', '«', '»'

    def load(self, s):
        if self.SEL_A in s:
            a, rest = s.split(self.SEL_A, 1)
            sel, b = rest.split(self.SEL_B, 1)
            self.buf = (a + sel + b).encode('utf-8')
            self.anchor = len(a.encode('utf-8'))
            self.caret = self.anchor + len(sel.encode('utf-8'))
        else:
            a, b = s.split(self.CARET, 1) if self.CARET in s else (s, '')
            self.buf = (a + b).encode('utf-8')
            self.caret = self.anchor = len(a.encode('utf-8'))
        self.autoc = None
        self.callbacks = []

    def dump(self):
        t = self.buf
        if self.caret == self.anchor:
            return (t[:self.caret] + self.CARET.encode() + t[self.caret:]).decode('utf-8')
        s, e = sorted((self.caret, self.anchor))
        return (t[:s] + self.SEL_A.encode() + t[s:e] + self.SEL_B.encode() + t[e:]).decode('utf-8')

    def text(self):
        return self.buf.decode('utf-8')

    # --- Scintilla / PythonScript 3 ------------------------------------------------------------------------
    def getText(self):
        return self.buf.decode('utf-8')

    def getTextRange(self, start, end):
        return self.buf[start:end].decode('utf-8')

    def getCharAt(self, pos):
        if 0 <= pos < len(self.buf):
            v = self.buf[pos]
            return v - 256 if v > 127 else v
        return 0

    def getLength(self):
        return len(self.buf)

    def getCodePage(self):
        return 65001

    def getCurrentPos(self):
        return self.caret

    def getSelectionStart(self):
        return min(self.caret, self.anchor)

    def getSelectionEnd(self):
        return max(self.caret, self.anchor)

    def setSelection(self, caret, anchor):
        self.caret, self.anchor = caret, anchor

    def gotoPos(self, pos):
        self.caret = self.anchor = pos

    def getSelText(self):
        return self.buf[self.getSelectionStart():self.getSelectionEnd()].decode('utf-8')

    def lineFromPosition(self, pos):
        return self.buf[:pos].count(b'\n')

    def positionFromLine(self, line):
        p = 0
        for _ in range(line):
            p = self.buf.index(b'\n', p) + 1
        return p

    def getLineEndPosition(self, line):
        p = self.positionFromLine(line)
        e = self.buf.find(b'\n', p)
        e = len(self.buf) if e < 0 else e
        return e - 1 if e > p and self.buf[e - 1:e] == b'\r' else e

    def getLine(self, line):
        p = self.positionFromLine(line)
        e = self.buf.find(b'\n', p)
        return self.buf[p:len(self.buf) if e < 0 else e + 1].decode('utf-8')

    def getCurLine(self):
        return self.getLine(self.lineFromPosition(self.caret))

    def setText(self, s):
        self.buf = s.encode('utf-8')
        self.caret = self.anchor = 0

    def insertText(self, pos, s):
        b = s.encode('utf-8')
        self.buf = self.buf[:pos] + b + self.buf[pos:]
        if self.caret > pos:
            self.caret += len(b)
        if self.anchor > pos:
            self.anchor += len(b)

    def setTarget(self, start, end):
        self.target = (start, end)

    def replaceTarget(self, s):
        b = s.encode('utf-8')
        start, end = self.target
        self.buf = self.buf[:start] + b + self.buf[end:]
        self.caret = self.anchor = start + len(b)
        return len(b)

    def tab(self):
        self.insertText(self.caret, '\t')
        self.caret = self.anchor = self.caret + 1

    def autoCGetSeparator(self):
        return 32

    def autoCSetSeparator(self, c):
        pass

    def autoCSetCancelAtStart(self, b):
        pass

    def autoCSetFillUps(self, s):
        pass

    def autoCCancel(self):
        pass

    def autoCShow(self, length, items):
        self.autoc = (length, items)

    def callback(self, fn, notifications):
        self.callbacks.append(fn)

    def clearCallbacks(self, fn):
        self.callbacks = [f for f in self.callbacks if f != fn]


class Notepad:
    def __init__(self):
        self.lang = LANGTYPE.HTML
        self.filename = 'new 1'
        self.prompt_answer = None
        self.messages = []
        self.config_dir = None

    def getLangType(self):
        return self.lang

    def getCurrentFilename(self):
        return self.filename

    def prompt(self, prompt, title, default=''):
        return self.prompt_answer

    def messageBox(self, message, title='', flags=0):
        self.messages.append(message)

    def getPluginConfigDir(self):
        return self.config_dir


editor = Editor()
notepad = Notepad()
