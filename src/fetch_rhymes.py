"""Builds src/rhymes.json {word: rhyme class} from the CMU Pronouncing Dictionary and a common-word list."""
import collections, json, re, urllib.request
get = lambda u: urllib.request.urlopen(u, timeout=60).read().decode('latin-1').splitlines()
common = get('https://raw.githubusercontent.com/first20hours/google-10000-english/master/google-10000-english-no-swears.txt')[:9000]
EXTRA = 'woe thine thee thy doth sigh weep moan gloom bloom doom moonlight twilight starlight dew hue rue bough vale dale glade shade nightingale lark rose repose prose dove yore lore nevermore implore rapping tapping napping snowy lovely afar bower hour shore gore lea sorrow morrow borrow tomorrow diamond wonder thunder asunder tyger tiger temperate untrimmed owes grows ember december'.split()
say = {}
for l in get('https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict'):
    w, *ph = l.split('#')[0].split()
    if '(' not in w: say[w] = ph
words = [w for w in dict.fromkeys(common + EXTRA) if w in say and w.isalpha() and len(w) <= 12]


def tail(ph):
    s = [i for i, p in enumerate(ph) if p[-1] == '1'] or [i for i, p in enumerate(ph) if p[-1].isdigit()]
    return ' '.join(re.sub(r'\d', '', p) for p in ph[s[-1]:]) if s else None


by = collections.defaultdict(list)
for w in words:
    if tail(say[w]): by[tail(say[w])].append(w)
by = {k: v for k, v in by.items() if len(v) > 1}
json.dump({w: i for i, k in enumerate(sorted(by)) for w in by[k]}, open('src/rhymes.json', 'w'), separators=(',', ':'))
print(sum(map(len, by.values())), 'words in', len(by), 'rhyme classes', by['AY T'][:12])
