# Notepad++ RT: tests of the Python 3 port of Zen Coding - Python against the Npp stand-in (Npp.py here), set
# up like the plugin does it (scripts folder first on sys.path, then the user's folder with my_zen_settings.py).
# In the texts K is the caret and A ... B a selection (as Npp.Editor.load / dump use them).
#   python -I -X utf8 test_zen.py <plugin source>\ZenCodingPython <folder for the test files>
import base64, os, pickle, struct, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
zen_dir = os.path.abspath(sys.argv[1])
os.makedirs(sys.argv[2], exist_ok=True)
tmp = tempfile.mkdtemp(prefix='zen-test-', dir=sys.argv[2])
config = os.path.join(tmp, 'config')
user_dir = os.path.join(config, 'ZenCodingPython')
os.makedirs(user_dir)
with open(os.path.join(user_dir, 'my_zen_settings.py'), 'w') as f:
    f.write("my_zen_settings = {'html': {'abbreviations': {'demo': '<div id=\"demo\"></div>'}}}\n")
sys.path.insert(0, HERE)
sys.path.insert(1, zen_dir)
sys.path.insert(2, user_dir)
sys.dont_write_bytecode = True

import Npp
Npp.notepad.config_dir = config
import npp_zen_coding as z
import zencoding

e, n = Npp.editor, Npp.notepad
K, A, B = e.CARET, e.SEL_A, e.SEL_B
fails = []


def check(name, got, want):
    ok = got == want
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else '\n       got  %r\n       want %r' % (got, want)))
    if not ok:
        fails.append(name)


def run(text, fn, *args, lang=None):
    n.lang = Npp.LANGTYPE.HTML if lang is None else lang
    e.load(text.replace('|K', K))
    fn(*args)
    return e.dump()


def plain(s):
    return s.replace(K, '').replace(A, '').replace(B, '')


C = Npp.LANGTYPE.CSS
exp = lambda t, **kw: run(t, z.expand_abbreviation, False, **kw)

# expand abbreviation (the caret goes to the first empty place); '|K' in a text = the caret
check('expand ul>li*3', exp('ul>li*3|K'), '<ul>\n\t<li>' + K + '</li>\n\t<li></li>\n\t<li></li>\n</ul>')
check('expand after non-ASCII text (byte positions)', exp('Привет мир ul>li*2|K'),
      'Привет мир <ul>\n\t<li>' + K + '</li>\n\t<li></li>\n</ul>')
check('text node: caret like with ASCII text', exp('p{hello}|K'), '<p>' + K + 'hello</p>')
check('text node with non-ASCII text', exp('p{Привет}|K'), '<p>' + K + 'Привет</p>')
check('expand keeps the line indent', exp('\tul>li|K'), '\t<ul>\n\t\t<li>' + K + '</li>\n\t</ul>')
check('expand on line 3 only uses line 3', exp('<a>\nx\nem|K'), '<a>\nx\n<em>' + K + '</em>')
check('tab when there is nothing to expand', run('x |K', z.expand_abbreviation, True), 'x \t' + K)
check('user abbreviation from my_zen_settings.py', exp('demo|K'), '<div id="demo">' + K + '</div>')
check('filter |e (escape)', plain(exp('p|e|K')), '&lt;p&gt;&lt;/p&gt;')
check('filter |haml', plain(exp('div.a>p|haml|K')), '.a\n\t%p')
check('attributes [..]', plain(exp('a[title=x]|K')), '<a href="" title="x"></a>')
z.set_profile('html')
check('profile html: <br>', exp('br|K'), '<br>' + K)
z.set_profile('xhtml')
check('profile xhtml: <br/> (upstream style)', exp('br|K'), '<br/>' + K)
check('css pos:a', exp('pos:a|K', lang=C), 'position:absolute;' + K)
check('css p (caret inside)', exp('p|K', lang=C), 'padding:' + K + ';')
check('css bd+', exp('bd+|K', lang=C), 'border:1px solid #000;' + K)

# wrap, comment, math, numbers, tags, lines
n.prompt_answer = 'div.x'
check('wrap with abbreviation', plain(run(A + 'hello' + B, z.wrap_with_abbreviation)), '<div class="x">hello</div>')
check('wrap non-ASCII text', plain(run(A + 'Жук' + B, z.wrap_with_abbreviation)), '<div class="x">Жук</div>')
check('toggle comment (html)', plain(run(A + '<p>x</p>' + B, z.toggle_comment)), '<!-- <p>x</p> -->')
check('toggle comment (css)', plain(run('a{' + A + 'color:red;' + B + '}', z.toggle_comment, lang=C)),
      'a{/* color:red; */}')
check('evaluate math', run('2*3|K', z.evaluate_math_expression), '6' + K)
check('increment number (selected)', run('a 9|K b', z.increment_number, 1), 'a ' + A + '10' + B + ' b')
check('increment again', (z.increment_number(1), e.dump())[1], 'a ' + A + '11' + B + ' b')
check('decrement number', run('a 10|K b', z.increment_number, -1), 'a ' + A + '9' + B + ' b')
check('increment after non-ASCII', run('Жжж 9|K', z.increment_number, 1), 'Жжж ' + A + '10' + B)
check('split tag (upstream <div/>)', plain(run('<div>|K</div>', z.split_join_tag)), '<div/>')
check('join tag', plain(run('<div |K/>', z.split_join_tag)), '<div></div>')
check('remove tag', plain(run('<div><p>x|K</p></div>', z.remove_tag)), '<div>x</div>')
check('merge lines', plain(run(A + '<p>\n\tx\n</p>' + B, z.merge_lines)), '<p>x</p>')

# moving and selecting
# (upstream: the edit point search does not start at the very first or last position of the document)
check('next edit point', run('x|K<a href=""></a>', z.next_edit_point), 'x<a href="' + K + '"></a>')
check('prev edit point', run('<a href=""></a>|K x', z.prev_edit_point), '<a href="">' + K + '</a> x')
check('next edit point after non-ASCII', run('Ж|K<a href=""></a>', z.next_edit_point), 'Ж<a href="' + K + '"></a>')
check('balance outward: 1st', run('<div><p>te|Kxt</p></div>', z.match_pair_outward), '<div><p>' + A + 'text' + B + '</p></div>')
z.match_pair_outward()
check('balance outward: 2nd', e.dump(), '<div>' + A + '<p>text</p>' + B + '</div>')
check('balance outward around non-ASCII', run('<b>Пр|Kивет</b>', z.match_pair_outward), '<b>' + A + 'Привет' + B + '</b>')
run('<div><p>te|Kxt</p></div>', z.match_pair_outward)   # inward goes back along the last outward matches
z.match_pair_outward()
z.match_pair_outward()
check('balance outward: 3rd', e.dump(), A + '<div><p>text</p></div>' + B)
z.match_pair_inward()
check('balance inward', e.dump(), '<div>' + A + '<p>text</p>' + B + '</div>')
check('go to matching pair', run('<div>|K<p>x</p></div>', z.go_to_matching_pair), '<div><p>x' + K + '</p></div>')
check('select next item', run('|K<div class="a b"></div>', z.select_next_item), '<' + A + 'div' + B + ' class="a b"></div>')
check('select previous item', run('<div class="a b">|K</div>', z.select_previous_item), '<div class="' + A + 'a b' + B + '"></div>')
check('select previous item again', (z.select_previous_item(), e.dump())[1], '<div ' + A + 'class="a b"' + B + '></div>')

# images: size and base64
png = b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + struct.pack('>IIBBBBB', 3, 2, 8, 2, 0, 0, 0)
png += struct.pack('>I', zlib.crc32(png[12:29]) & 0xffffffff)
with open(os.path.join(tmp, 't.png'), 'wb') as f:
    f.write(png)
with open(os.path.join(tmp, 't.gif'), 'wb') as f:
    f.write(b'GIF89a' + struct.pack('<HH', 5, 4) + b'\x00\x00\x00;')
n.filename = os.path.join(tmp, 'page.html')
check('update image size (png)', plain(run('<img src="t.png" |K/>', z.update_image_size)),
      '<img src="t.png" width="3" height="2" />')
check('update image size (gif)', plain(run('<img src="t.gif" |K/>', z.update_image_size)),
      '<img src="t.gif" width="5" height="4" />')
out = run('<img src="t.pn|Kg" />', lambda: z._run_action('encode_decode_base64', z._npp_editor))
check('encode image to base64 (caret before the data)', out,
      '<img src="' + K + 'data:image/png;base64,%s" />' % base64.b64encode(png).decode())

# autocomplete and user entries
run('ar|K', z.show_autocomplete)
check('autocomplete list for "ar"', e.autoc is not None and 'area' in e.autoc[1].split('\n'), True)
check('autocomplete after non-ASCII text', plain(run('Привет|K', z.show_autocomplete)), 'Привет')
n.prompt_answer = 'bb'
run(A + '<b>x</b>' + B, z.add_entry, 'abbreviations')
check('add abbreviation message', n.messages[-1:], ['Abbreviation "bb" added and saved'])
pf = os.path.join(user_dir, 'user_settings.pickle')
check('user entries saved in the config folder', os.path.isfile(pf) and
      pickle.load(open(pf, 'rb'))['html']['abbreviations']['bb'], '<b>x</b>')
check('an abbreviation makes the element (upstream)', plain(exp('bb|K')), '<b></b>')
n.prompt_answer = 'bs'
run(A + 'hi <b>x</b>' + B, z.add_entry, 'snippets')
check('a snippet keeps its text', plain(exp('bs|K')), 'hi <b>x</b>')

filters = sorted(vars(zencoding)['__filters'])
check('all filters loaded (files with "-" too)', [f for f in ('c', 'css', 'e', 'fc', 'haml', 'html', 's', 't', 'xsd', 'xsl', '_format')
                                                   if f not in filters], [])
print('test files: ' + tmp)
print('%d failed' % len(fails) if fails else 'all ok')
sys.exit(1 if fails else 0)
