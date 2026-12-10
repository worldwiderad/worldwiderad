#!/usr/bin/env python3
"""Write the blue highlight layers for the score on the homepage: static/score/motif-*.svg.

Each layer marks every return of one idea in 4part. The notes are read back from static/score/piece.svg
(one 20-unit lane per track, 5940 units across for 9:53), so the layers always line up with the drawing.

    python3 _tools/score/motifs.py          # rewrite the five layers
    python3 _tools/score/motifs.py --list   # also print where each idea was found

The ideas, and how each is found:
  call   the horn call: a long note, then quick repeats of it (0:02), and the tune it grows into at 2:51
  run    fast rising scales of at least a fifth, with the timpani rolls that lead into two of them
  rock   the two-note rocking figure of Part II, and its last return in the piano at 9:29
  arp    rolled and broken chords: Part III's tuned percussion, the piano from 7:39, the ending
  theme  the nine-note theme of Part IV (its last five notes, the first one doubled, in the horns at 6:18)
"""
import re, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SVG = os.path.join(ROOT, 'static', 'score', 'piece.svg')
GROUPS = [('Woodwinds', 11), ('Horns', 6), ('Brass', 10), ('Percussion', 10), ('Keys', 6), ('Strings', 5)]
W, H0, H1, P, S = 0, 11, 17, 27, 43          # first lane of woodwinds, horns, brass, percussion, strings
K = 37                                       # first lane of harp, synth, piano
LEN = 593.32                                 # seconds; the drawing is 5940 units wide
RANGE = {37: 63, 41: 81, 43: 73, 44: 67}     # semitone range of the tracks whose range can't be read off their levels

def load():
    d = re.search(r' d="([^"]+)"', open(SVG).read()).group(1)
    raw = [(float(a), float(b), float(c)) for a, b, c in re.findall(r'M([\d.]+) ([\d.]+)h([\d.]+)', d)]
    tops, y = [], 0
    for _, n in GROUPS:
        for _ in range(n): tops.append(y); y += 20
        y += 26
    tracks = []
    for k, top in enumerate(tops):
        ns = sorted((x, yy, l) for x, yy, l in raw if top <= yy < top + 20.001)
        levels = sorted(set(round(n[1] - top, 1) for n in ns))
        rng = RANGE.get(k, 0)
        if not rng:                          # the range for which every level lands on a whole semitone
            for r in range(1, 128):
                q = [(v - 2) / 15 * r for v in levels]
                if len(set(round(v) for v in q)) == len(levels) and max(abs(v - round(v)) for v in q) < 0.3: rng = r; break
        # each note: time (s), pitch in semitones above the track's lowest note, then its x, y, length as drawn
        tracks.append([(x / 5940 * LEN, rng - round((yy - top - 2) / 15 * rng), x, yy, l) for x, yy, l in ns])
    return tracks

def pick(tr, k, t0, t1, keep=None):
    return [(k, n) for n in tr[k] if t0 <= n[0] < t1 and (keep is None or keep(n))]

def leaping(ns):
    """Notes that sit in a quick figure moving by a third or more: the arpeggios of the ending."""
    out = []
    for i, n in enumerate(ns):
        a = i and n[0] - ns[i - 1][0] <= 0.26 and abs(n[1] - ns[i - 1][1]) >= 3
        b = i + 1 < len(ns) and ns[i + 1][0] - n[0] <= 0.26 and abs(ns[i + 1][1] - n[1]) >= 3
        if a or b: out.append(n)
    return out

def find(tr):
    found = {m: [] for m in ('call', 'run', 'rock', 'arp', 'theme')}
    log = {m: {} for m in found}
    def add(m, items, what):
        found[m] += items
        if items: log[m].setdefault(what, []).append(min(n[0] for _, n in items))

    # call: three equal notes, the second and third arriving 0.9 s and about 0.1 s later
    for k in list(range(W, P)) + list(range(S, S + 5)):
        ns = tr[k]
        for i in range(len(ns) - 2):
            a, b, c = ns[i], ns[i + 1], ns[i + 2]
            if a[3] == b[3] == c[3] and 0.8 <= b[0] - a[0] <= 1.0 and 0.08 <= c[0] - b[0] <= 0.25:
                tune = 165 < a[0] < 200          # in D major it runs on into a twelve-second tune
                add('call', pick(tr, k, a[0], a[0] + (11.95 if tune else 3.0)), 'tune' if tune else 'call')
    for k in (W + 1, W + 2, W + 5, W + 6, W + 7, W + 9, H0, H1, S):   # the tune handed round quietly afterwards
        add('call', pick(tr, k, 212, 256), 'tune, passed round')

    # run: at least six notes less than 0.17 s apart that climb a fifth or more
    for k in list(range(W, P)) + list(range(K, K + 6)) + list(range(S, S + 5)):
        ns, i = tr[k], 0
        while i < len(ns):
            j = i
            while j + 1 < len(ns) and ns[j + 1][0] - ns[j][0] <= 0.165: j += 1
            g = ns[i:j + 1]
            if len(g) >= 6 and g[-1][0] - g[0][0] <= 1.7:
                top = max(n[1] for n in g[-2:]); low = min(n[1] for n in g[:2])
                ups = sum(1 for a, b in zip(g, g[1:]) if b[1] >= a[1])
                if top - low >= 7 and ups >= 0.7 * (len(g) - 1): add('run', [(k, n) for n in g], 'run')
            i = j + 1
    add('run', pick(tr, P, 6.8, 9.05), 'roll'); add('run', pick(tr, P, 523.5, 526.65), 'roll')

    # rock: Part II is built on it, first in the strings, then woodwinds and piano, then one keyboard
    for k in (S, S + 2, S + 3): add('rock', pick(tr, k, 99.0, 166.2), 'strings')
    for k in list(range(W + 1, W + 11)) + [K + 4]: add('rock', pick(tr, k, 135.0, 166.2), 'woodwinds and piano')
    add('rock', pick(tr, K + 3, 166.2, 256), 'keyboard')
    add('rock', pick(tr, K + 4, 568.5, 578.5), 'piano, at the end')

    # arp: rolled chords in Part III, the piano of Part IV, and everything that arpeggiates in the ending
    add('arp', pick(tr, P + 5, 265.0, 325.0), 'rolled chords')
    for k in (P + 3, P + 5, W): add('arp', pick(tr, k, 325.0, 352.0), 'broken chords')
    add('arp', pick(tr, K, 352.0, 372.5), 'harp')
    add('arp', pick(tr, K + 4, 458.5, 526.5), 'piano'); add('arp', pick(tr, K, 492.0, 526.5), 'piano')
    for k in (K, K + 4): add('arp', pick(tr, k, 526.5, 562.6), 'ending')
    for k in (W, W + 1, W + 2, W + 3, W + 4, W + 5, H0, H0 + 2, H0 + 4):
        add('arp', [(k, n) for n in leaping([n for n in tr[k] if 526.5 <= n[0] < 547])], 'ending')

    # theme: horns, then trumpets, then the full nine notes in a woodwind; the ending; the piano's last line
    for k in (H0, H0 + 2, H0 + 4): add('theme', pick(tr, k, 377.4, 384.6), 'horns')
    for k in (H1, H1 + 1, H1 + 2): add('theme', pick(tr, k, 386.4, 393.5), 'trumpets')
    add('theme', pick(tr, W + 1, 408.9, 418.0), 'woodwind'); add('theme', pick(tr, W + 3, 417.9, 424.3), 'woodwind')
    add('theme', pick(tr, S, 526.5, 566.6), 'ending')
    slow = lambda ns: [n for i, n in enumerate(ns) if n[4] >= 6 or (i + 1 < len(ns) and ns[i + 1][0] - n[0] >= 0.35)]
    for k in (W, W + 1, W + 7):
        add('theme', [(k, n) for n in slow([n for n in tr[k] if 526.55 <= n[0] < 535.0])], 'ending')
    for k in (W + 6, W + 7, W + 8): add('theme', pick(tr, k, 535.4, 544.6), 'ending')
    add('theme', pick(tr, K + 4, 562.6, 568.5), 'piano, at the end')
    return found, log

def write(found):
    for m, items in found.items():
        seen, d = set(), []
        for _, n in sorted(items, key=lambda it: (it[1][3], it[1][2])):
            key = (n[2], n[3], n[4])
            if key in seen: continue
            seen.add(key)
            d.append('M%g %.1fh%g' % (n[2], n[3], n[4]))
        out = os.path.join(ROOT, 'static', 'score', 'motif-%s.svg' % m)
        open(out, 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 5940 1090" preserveAspectRatio="none">'
                             '<path fill="none" stroke="#2340a8" stroke-width="5" d="%s"/></svg>\n' % ''.join(d))
        print('%-6s %5d notes  %s' % (m, len(seen), os.path.relpath(out, ROOT)))

if __name__ == '__main__':
    found, log = find(load())
    write(found)
    if '--list' in sys.argv:
        mmss = lambda s: '%d:%02d' % (s // 60, s % 60)
        for m in log:
            for what, ts in log[m].items():
                print(' ', m, '-', what + ':', ' '.join(sorted(set(mmss(t) for t in ts), key=lambda v: (len(v), v))))
