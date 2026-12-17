#!/usr/bin/env python3
"""Cross-reference the creator's database (official_pokedex.json) with our species, encounter and location data.
Writes OFFICIAL_REPORT.md and public/data/map_regions.json (map regions taken from the creator's database, each with its source).
Schema and meanings come from the generator tools/sfr/se/gen_docs.py and tools/sfr/se/docs_template.html.
Exits 1 only on extraction or integrity errors; differences between the datasets are reported as warnings."""
import collections, json, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
data = root / 'public/data'
rd = lambda n: json.loads((data / n).read_text(encoding='utf-8'))
off, ometa = rd('official_pokedex.json'), rd('official_pokedex_meta.json')
ours = rd('pokemon.json')['species']
recs = rd('encounters.json')['records']
locdb = rd('locations.json')['locations']
errors, warnings, lines_extra = [], [], []

EXPECTED = ['k', 'n', 'num', 't', 's', 'ab', 'abk', 'lu', 'tm', 'ev', 'cat', 'desc', 'loc']
sp = off.get('species', [])
moves, abil = off.get('moves', {}), off.get('abilities', {})

if not ometa.get('build_matches_pinned'):
    errors.append('build id in the page (' + str(ometa.get('build_id')) + ') does not match the pinned commit ' + str(ometa.get('pinned_commit')))
if ometa.get('marker_count') != 1:
    warnings.append('const DATA marker occurs ' + str(ometa.get('marker_count')) + ' times')
if ometa.get('char_after_data') != ';':
    warnings.append('character after the decoded object is ' + repr(ometa.get('char_after_data')))

fields = collections.Counter(f for s in sp for f in s)
missing_fields = [f for f in EXPECTED if fields[f] != len(sp)]
if missing_fields:
    errors.append('expected species fields not present on every species: ' + ', '.join(missing_fields))
extra_fields = sorted(f for f in fields if f not in EXPECTED)
if extra_fields:
    warnings.append('species fields outside the documented set: ' + ', '.join(extra_fields))
keys = collections.Counter(s['k'] for s in sp)
if any(c > 1 for c in keys.values()):
    errors.append('duplicate species keys: ' + ', '.join(k for k, c in keys.items() if c > 1)[:200])

bad_rows = [(s['k'], r) for s in sp for r in s.get('loc', []) if not (isinstance(r, list) and len(r) == 8)]
if bad_rows:
    errors.append(str(len(bad_rows)) + ' loc rows are not 8 elements long, e.g. ' + json.dumps(bad_rows[:2]))
bad_mv = sorted({m for s in sp for m in [x[1] for x in s.get('lu', [])] + list(s.get('tm', [])) if m not in moves})
if bad_mv:
    errors.append(str(len(bad_mv)) + ' move keys not in moves dictionary: ' + ', '.join(bad_mv[:10]))
bad_ab = sorted({a for s in sp for a in s.get('abk', []) if a not in abil})
if bad_ab:
    warnings.append(str(len(bad_ab)) + ' ability keys not in abilities dictionary: ' + ', '.join(bad_ab[:10]))

rows = [(s['k'], r) for s in sp for r in s.get('loc', []) if isinstance(r, list) and len(r) == 8]
off_maps = {r[7] for _, r in rows}
reg_rows = collections.Counter(r[0] for _, r in rows)
meth_rows = collections.Counter(r[3] for _, r in rows)
time_rows = collections.Counter(r[6] or '(blank)' for _, r in rows)
reg_of_map = collections.defaultdict(set)
place_of_map = {}
for _, r in rows:
    reg_of_map[r[7]].add(r[0])
    place_of_map.setdefault(r[7], (r[1], r[2]))
multi = {m: sorted(v) for m, v in reg_of_map.items() if len(v) > 1}
if multi:
    errors.append(str(len(multi)) + ' maps have more than one region in the official data: ' + json.dumps(dict(list(multi.items())[:5])))
reg_maps = collections.Counter(next(iter(v)) for v in reg_of_map.values())

# ---- species cross-reference
ours_by = {s['id']: s for s in ours}
off_by = {s['k']: s for s in sp}
only_off = sorted(k for k in off_by if k not in ours_by)
only_ours = sorted(k for k in ours_by if k not in off_by)
if only_off:
    warnings.append(str(len(only_off)) + ' official species are not in our species data: ' + ', '.join(only_off[:15]))
SO = ['baseHP', 'baseAttack', 'baseDefense', 'baseSpAttack', 'baseSpDefense', 'baseSpeed']
tname = lambda t: t[len('TYPE_'):].replace('_', ' ').title()
diffs = collections.defaultdict(list)
for k in sorted(set(off_by) & set(ours_by)):
    o, u = off_by[k], ours_by[k]
    if o['n'] != u.get('name'):
        diffs['name'].append((k, u.get('name'), o['n']))
    if (o['num'] or 0) != (u.get('natDexNumber') or 0):
        diffs['dex number'].append((k, u.get('natDexNumber'), o['num']))
    ut = list(dict.fromkeys(tname(x) for x in u.get('types', [])))
    if ut != o['t']:
        diffs['types'].append((k, ut, o['t']))
    us = [u['stats'].get(f) for f in SO]
    if us != o['s']:
        diffs['base stats'].append((k, us, o['s']))
    ua = [a for a in u.get('abilities', []) if a != 'ABILITY_NONE']
    if ua != o['abk']:
        diffs['abilities'].append((k, ua, o['abk']))
    ue = sorted(ours_by.get(e.get('target'), {}).get('name', str(e.get('target'))) for e in u.get('evolutions', []))
    oe = sorted(e[2] for e in o['ev'])
    if len(ue) != len(oe):
        diffs['evolution count'].append((k, len(ue), len(oe)))
    elif ue != oe:
        diffs['evolution targets'].append((k, ue, oe))

# ---- encounter cross-reference (apply the generator's own selection rules to our records)
METH = {'land_mons': 'Grass/Cave', 'water_mons': 'Surfing', 'rock_smash_mons': 'Rock Smash', 'hidden_mons': 'Hidden'}
def meth(r):
    return (r['rod'] or 'fishing').replace('_', ' ').title() if r['method'] == 'fishing_mons' else METH.get(r['method'], r['method'])
strip = lambda b: re.sub(r'_(Morning|Day|Evening|Night)$', '', b or '')
first_label, base_species = {}, collections.defaultdict(set)
skipped = collections.Counter()
skip_by_map = collections.defaultdict(set)
ours_agg = {}
for r in recs:
    if not r.get('for_maps') or not r.get('map'):
        skipped['battle facility group'] += 1
        continue
    m, lab = r['map'], strip(r['base_label'])
    if 'LeafGreen' in lab:
        skipped['LeafGreen table'] += 1; skip_by_map[m].add('LeafGreen table'); continue
    post = r.get('after_sinnoh_league')
    if not post:
        fl = first_label.setdefault(m, lab)
        if fl != lab and 'ALTERING' not in m and 'PAL_PARK' not in m:
            skipped['not the first header for the map'] += 1; skip_by_map[m].add('not the first header'); continue
    if r['species'] == 'SPECIES_NONE':
        skipped['SPECIES_NONE slot'] += 1; skip_by_map[m].add('SPECIES_NONE'); continue
    if post:
        if r['species'] in base_species[(m, r['method'])]:
            skipped['post-League species already in the base table'] += 1; skip_by_map[m].add('post-League duplicate'); continue
        t = 'After Sinnoh League'
    else:
        base_species[(m, r['method'])].add(r['species'])
        t = r.get('time_of_day') or 'Any'
    a = ours_agg.setdefault((r['species'], m, meth(r)), [r['min_level'], r['max_level'], set()])
    a[0] = min(a[0], r['min_level']); a[1] = max(a[1], r['max_level']); a[2].add(t)
def ttext(times):
    tt = '' if 'Any' in times or len(times) >= 3 else '/'.join(sorted(times))
    return 'After Sinnoh League' if 'After Sinnoh League' in times else tt
off_agg = {(k, r[7], r[3]): r for k, r in rows}
ok = set(off_agg); uk = set(ours_agg)
only_o_keys, only_u_keys = sorted(ok - uk), sorted(uk - ok)
lvl_diff = [(k, off_agg[k][4:6], ours_agg[k][:2]) for k in sorted(ok & uk) if off_agg[k][4:6] != ours_agg[k][:2]]
time_diff = [(k, off_agg[k][6], ttext(ours_agg[k][2])) for k in sorted(ok & uk) if off_agg[k][6] != ttext(ours_agg[k][2])]
our_maps = sorted({r['map'] for r in recs if r.get('for_maps') and r.get('map')})
comp_maps = {k[1] for k in ours_agg}
only_off_maps = sorted(off_maps - set(our_maps))
only_our_maps = [m for m in our_maps if m not in off_maps]

# ---- map regions from the creator's database
loc_by = {l['id']: l for l in locdb}
SRC = 'official_pokedex.json loc[0], produced by the creator generator tools/sfr/se/gen_docs.py region_of() (map folder-name suffix rule)'
entries, stat = [], collections.Counter()
for m in our_maps:
    l = loc_by.get(m) or {}
    o = next(iter(reg_of_map[m])) if m in reg_of_map else None
    u = l.get('region')
    if o and u:
        st = 'agree' if (o == u or (o == 'Sevii Islands' and u == 'Kanto')) else 'conflict'
    elif o:
        st = 'official_only'
    elif u:
        st = 'upstream_only'
    else:
        st = 'unresolved'
    stat[st] += 1
    pn = place_of_map.get(m, (None, None))[0]
    dn = (l.get('display_name') or '').replace('{AQUA}', 'Aqua').replace('{MAGMA}', 'Magma')
    entries.append({'map': m, 'region': o or u, 'region_source': SRC if o else ('map.json region field' if u else None),
                    'official_region': o, 'upstream_region': u, 'status': st,
                    'official_place': pn, 'our_display_name': l.get('display_name'), 'place_matches': (pn == dn) if pn and dn else None})
(data / 'map_regions.json').write_text(json.dumps({'upstream_commit': ometa.get('pinned_commit'), 'source_note': SRC, 'summary': dict(stat), 'entries': entries}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
conf = [e for e in entries if e['status'] == 'conflict']
placediff = [e for e in entries if e['place_matches'] is False]
if conf:
    warnings.append(str(len(conf)) + ' maps where the creator region and the map.json region disagree: ' + json.dumps([(e['map'], e['official_region'], e['upstream_region']) for e in conf[:8]]))

def ex(lst, n=8):
    return json.dumps(lst[:n], ensure_ascii=False)
L = ['# Official Pokedex Cross-Reference', '',
     '## Source', '- File: ' + str(ometa['source_file']) + ' (' + str(ometa['bytes']) + ' bytes, sha256 ' + str(ometa['sha256'])[:16] + '...)',
     '- Build id in page: ' + str(ometa.get('build_id')) + ' | matches pinned commit: ' + str(ometa.get('build_matches_pinned')),
     '- const DATA at line ' + str(ometa.get('line_number')) + ', ' + str(ometa.get('data_chars')) + ' characters, top-level keys: ' + ', '.join(ometa.get('top_level_keys', [])),
     '', '## Database counts',
     '- Species: ' + str(len(sp)) + ' (ours: ' + str(len(ours)) + ')',
     '- Species with wild locations: ' + str(sum(1 for s in sp if s.get('loc'))),
     '- Location rows: ' + str(len(rows)) + ' across ' + str(len(off_maps)) + ' distinct map ids',
     '- Moves: ' + str(len(moves)) + ' | Abilities: ' + str(len(abil)),
     '- Level-up entries: ' + str(sum(len(s['lu']) for s in sp)) + ' | Teachable-move entries: ' + str(sum(len(s['tm']) for s in sp)) + ' | Evolution entries: ' + str(sum(len(s['ev']) for s in sp)),
     '- Species fields (count): ' + ', '.join(f + '=' + str(c) for f, c in fields.items()),
     '- Move fields: ' + ', '.join(sorted({f for v in moves.values() for f in v})) + ' | Ability fields: ' + ', '.join(sorted({f for v in abil.values() for f in v})),
     '- Location rows by region: ' + ', '.join(k + '=' + str(v) for k, v in reg_rows.most_common()),
     '- Maps by region: ' + ', '.join(k + '=' + str(v) for k, v in reg_maps.most_common()),
     '- Location rows by method: ' + ', '.join(k + '=' + str(v) for k, v in meth_rows.most_common()),
     '- Location rows by time text: ' + ', '.join(k + '=' + str(v) for k, v in time_rows.most_common()),
     '', '## Errors'] + (['- ' + e for e in errors] or ['- none']) + ['', '## Warnings'] + (['- ' + w for w in warnings] or ['- none'])
L += ['', '## Species cross-reference',
      '- Common species: ' + str(len(set(off_by) & set(ours_by))) + ' | official only: ' + str(len(only_off)) + ' | ours only: ' + str(len(only_ours)),
      '- Ours-only examples (id: name): ' + ', '.join(k + ': ' + str(ours_by[k].get('name')) for k in only_ours[:25])]
for f, v in sorted(diffs.items()):
    L.append('- Difference in ' + f + ': ' + str(len(v)) + ' species, e.g. ' + ex(v, 5))
if not diffs:
    L.append('- No differences in name, dex number, types, stats, abilities or evolutions among common species')
L += ['', '## Encounter cross-reference (our records filtered by the creator generator rules)',
      '- Our records: ' + str(len(recs)) + ' | skipped by rule: ' + ', '.join(k + '=' + str(v) for k, v in skipped.most_common()),
      '- Comparable (species, map, method) keys: ours ' + str(len(uk)) + ' vs official ' + str(len(ok)) + ' | common ' + str(len(ok & uk)),
      '- Official keys missing from ours: ' + str(len(only_o_keys)) + ' ' + ex(only_o_keys),
      '- Our keys missing from official: ' + str(len(only_u_keys)) + ' ' + ex(only_u_keys),
      '- Level range differences: ' + str(len(lvl_diff)) + ' ' + ex(lvl_diff, 5),
      '- Time text differences: ' + str(len(time_diff)) + ' ' + ex(time_diff, 5),
      '- Our encounter maps: ' + str(len(our_maps)) + ' | in official: ' + str(len(set(our_maps) & off_maps)) + ' | official-only maps: ' + str(len(only_off_maps)) + ' ' + ex(only_off_maps),
      '- Our maps absent from official: ' + str(len(only_our_maps)) + ' ' + ex([(m, sorted(skip_by_map.get(m, []))) for m in only_our_maps], 12),
      '', '## Map regions resolved from the creator database',
      '- Status counts: ' + ', '.join(k + '=' + str(v) for k, v in stat.most_common()),
      '- Place name differs from our display name: ' + str(len(placediff)) + ' ' + ex([(e['map'], e['official_place'], e['our_display_name']) for e in placediff], 8),
      '- Unresolved: ' + ex([e['map'] for e in entries if e['status'] == 'unresolved'], 25)]
(root / 'OFFICIAL_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
sys.exit(1 if errors else 0)
