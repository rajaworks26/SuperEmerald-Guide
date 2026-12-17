#!/usr/bin/env python3
"""Compare the originally published creator database with the one regenerated from the pinned commit. Writes VERSION_REPORT.md."""
import collections, json, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
data = root / 'public/data'
rd = lambda n: json.loads((data / n).read_text(encoding='utf-8'))
a, am = rd('official_pokedex_published.json'), rd('official_pokedex_published_meta.json')
b, bm = rd('official_pokedex.json'), rd('official_pokedex_meta.json')
L = ['# Published vs Regenerated Pokedex', '',
     '- Published build id: ' + str(am.get('build_id')) + ' (matches pinned: ' + str(am.get('build_matches_pinned')) + ') sha256 ' + str(am.get('sha256'))[:16],
     '- Regenerated build id: ' + str(bm.get('build_id')) + ' (matches pinned: ' + str(bm.get('build_matches_pinned')) + ') sha256 ' + str(bm.get('sha256'))[:16],
     '- Identical file: ' + str(am.get('sha256') == bm.get('sha256')),
     '- Species: ' + str(len(a['species'])) + ' -> ' + str(len(b['species'])) + ' | moves: ' + str(len(a['moves'])) + ' -> ' + str(len(b['moves'])) + ' | abilities: ' + str(len(a['abilities'])) + ' -> ' + str(len(b['abilities']))]
ak = {s['k']: s for s in a['species']}; bk = {s['k']: s for s in b['species']}
added, removed = sorted(set(bk) - set(ak)), sorted(set(ak) - set(bk))
L.append('- Species added: ' + str(len(added)) + ' ' + ', '.join(added[:20]))
L.append('- Species removed: ' + str(len(removed)) + ' ' + ', '.join(removed[:20]))
ch = collections.defaultdict(list)
for k in sorted(set(ak) & set(bk)):
    for f in bk[k]:
        if ak[k].get(f) != bk[k].get(f):
            ch[f].append(k)
for f, v in sorted(ch.items(), key=lambda x: -len(x[1])):
    L.append('- Field ' + f + ' changed on ' + str(len(v)) + ' species, e.g. ' + ', '.join(v[:8]))
for name in ('moves', 'abilities'):
    ma, mb = a[name], b[name]
    L.append('- ' + name + ': added ' + str(len(set(mb) - set(ma))) + ', removed ' + str(len(set(ma) - set(mb))) + ', changed ' + str(sum(1 for k in set(ma) & set(mb) if ma[k] != mb[k])))
ra = sum(len(s['loc']) for s in a['species']); rb = sum(len(s['loc']) for s in b['species'])
L.append('- Location rows: ' + str(ra) + ' -> ' + str(rb))
(root / 'VERSION_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
