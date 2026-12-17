#!/usr/bin/env python3
"""Detailed recheck of the creator's database against our data. Additive: reads official_pokedex.json, pokemon.json, encounters.json,
locations.json and the pinned upstream checkout; writes RECHECK_REPORT.md and public/data/map_regions_verified.json. Never changes our datasets.
Encounters are compared after applying the creator generator's selection rules to a copy of our records only."""
import collections, json, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
UP = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / '.upstream'
data = root / 'public/data'
rd = lambda n: json.loads((data / n).read_text(encoding='utf-8'))
off, ometa = rd('official_pokedex.json'), rd('official_pokedex_meta.json')
ours = rd('pokemon.json')['species']
recs = rd('encounters.json')['records']
locdb = rd('locations.json')['locations']
sp = off['species']
off_by = {s['k']: s for s in sp}
ours_by = {s['id']: s for s in ours}
L = ['# Recheck Report', '',
     '- Embedded build: ' + str(ometa.get('build_id')) + ' | pinned commit: ' + str(ometa.get('pinned_commit'))[:10] + ' | match: ' + str(ometa.get('build_matches_pinned')),
     '- Species: official ' + str(len(sp)) + ', ours ' + str(len(ours))]
pretty = lambda c, p: (c[len(p):] if c.startswith(p) else c).replace('_', ' ').title()

# ---------- species constants exactly as the generator reads them
num, alias = {}, {}
sf = UP / 'include/constants/species.h'
if sf.exists():
    for m in re.finditer(r'\b(SPECIES_\w+)\s*=\s*(\d+|SPECIES_\w+)\s*,', sf.read_text(encoding='utf-8', errors='replace')):
        (num if m.group(2).isdigit() else alias)[m.group(1)] = int(m.group(2)) if m.group(2).isdigit() else m.group(2)
first = {}
for k, n in num.items():
    first.setdefault(n, k)
def alias_chain(k):
    for _ in range(10):
        if k in alias:
            k = alias[k]
    return k
def ccanon(k):
    return first.get(num.get(alias_chain(k)), alias_chain(k))

# ---------- A. species not in the official database, classified from upstream source text
FLAGS = ['isMegaEvolution', 'isGigantamax', 'isPrimalReversion', 'isTeraForm', 'isUltraBurst', 'isTotem', 'isCosplayPikachu', 'isCapPikachu']
cache = {}
def lines_of(f):
    if f not in cache:
        p = UP / f
        cache[f] = p.read_text(encoding='utf-8', errors='replace').splitlines() if p.exists() else []
    return cache[f]
def src_text(u):
    out = []
    spans = []
    if u.get('alias'):
        d = u['alias']['defined_at']
        spans.append((d['file'], d['line_start'], d['line_end']))
    s = u.get('source') or {}
    if s.get('file'):
        spans.append((s['file'], s['line_start'], s['line_end']))
    for f, a, b in spans:
        out.append('\n'.join(lines_of(f)[a - 1:b]))
    return '\n'.join(out)
only_ours = sorted(k for k in ours_by if k not in off_by)
only_off = sorted(k for k in off_by if k not in ours_by)
cat = collections.defaultdict(list)
for k in only_ours:
    u = ours_by[k]
    t = src_text(u)
    hit = [f for f in FLAGS if re.search(r'\.%s\s*=\s*(1|TRUE)' % f, t)]
    stats = [v for v in (u.get('stats') or {}).values()]
    if hit:
        cat['generator excludes form flag ' + hit[0]].append(k)
    elif not u.get('name') or not any(v for v in stats if v):
        cat['no name or all-zero stats (generator skips)'].append(k)
    else:
        cat['not classifiable from source text (flag may come through macro arguments)'].append(k)
L += ['', '## Species present only in our data (' + str(len(only_ours)) + ') and only in the official data (' + str(len(only_off)) + ')']
for c, v in sorted(cat.items(), key=lambda x: -len(x[1])):
    L.append('- ' + c + ': ' + str(len(v)) + ' e.g. ' + ', '.join(k + ' (' + str(ours_by[k].get('name')) + ')' for k in v[:6]))
if only_off:
    L.append('- Official-only species: ' + ', '.join(only_off[:20]))
(data / 'species_only_ours.json').write_text(json.dumps({'classification': dict(cat)}, indent=1))

# ---------- B. stats / types / abilities on common species
SO = ['baseHP', 'baseAttack', 'baseDefense', 'baseSpAttack', 'baseSpDefense', 'baseSpeed']
tname = lambda t: t[len('TYPE_'):].replace('_', ' ').title()
common = sorted(set(off_by) & set(ours_by))
diffs = collections.defaultdict(list)
for k in common:
    o, u = off_by[k], ours_by[k]
    if o['n'] != u.get('name'): diffs['name'].append((k, u.get('name'), o['n']))
    if (o['num'] or 0) != (u.get('natDexNumber') or 0): diffs['dex number'].append((k, u.get('natDexNumber'), o['num']))
    ut = list(dict.fromkeys(tname(x) for x in u.get('types', [])))
    if ut != o['t']: diffs['types'].append((k, ut, o['t']))
    us = [u['stats'].get(f) for f in SO]
    if us != o['s']: diffs['base stats'].append((k, us, o['s']))
    ua = [a for a in u.get('abilities', []) if a != 'ABILITY_NONE']
    if ua != o['abk']: diffs['abilities'].append((k, ua, o['abk']))
L += ['', '## Common species (' + str(len(common)) + ')']
for f in ['name', 'dex number', 'base stats', 'types', 'abilities']:
    v = diffs.get(f, [])
    L.append('- ' + f + ' differences: ' + str(len(v)) + (' ' + json.dumps(v[:6], ensure_ascii=False) if v else ''))
for name in ('Togepi', 'Togetic', 'Togekiss'):
    ks = [k for k in common if off_by[k]['n'] == name]
    for k in ks:
        t = src_text(ours_by[k])
        m = re.search(r'\.types\s*=[^\n]*', t)
        L.append('- ' + k + ': ours ' + json.dumps([tname(x) for x in ours_by[k].get('types', [])]) + ' | official ' + json.dumps(off_by[k]['t']) + ' | source: ' + (m.group(0).strip() if m else 'types line not in captured text'))

# ---------- C. evolutions by canonical species identifier
ev_diff, ev_ok, ev_amb = [], 0, 0
by_name = collections.defaultdict(list)
for k, s in off_by.items():
    by_name[s['n']].append(k)
def derived_name(raw):
    return off_by[raw]['n'] if raw in off_by else pretty(raw, 'SPECIES_')
for k in common:
    u, o = ours_by[k], off_by[k]
    ue = sorted((pretty(e.get('method') or '', 'EVO_'), derived_name(e.get('target') or '')) for e in u.get('evolutions', []))
    oe = sorted((e[0], e[2]) for e in o['ev'])
    ue_t = sorted(t for _, t in ue); oe_t = sorted(t for _, t in oe)
    if ue_t == oe_t:
        ev_ok += 1
        for e in u.get('evolutions', []):
            n = derived_name(e.get('target') or '')
            if len(by_name.get(n, [])) > 1:
                ev_amb += 1
        continue
    why = []
    if len(ue_t) != len(oe_t): why.append('count %d vs %d' % (len(ue_t), len(oe_t)))
    for e in u.get('evolutions', []):
        raw = e.get('target') or ''
        c = alias_chain(raw)
        if raw not in off_by and c in off_by: why.append(raw + ' is an alias of ' + c + ' (official shows ' + off_by[c]['n'] + ')')
        elif raw not in off_by: why.append(raw + ' not in official species (form excluded by generator)')
    ev_diff.append((k, ue_t, oe_t, why[:3]))
L += ['', '## Evolution targets (compared through species identifiers, names only where the generator prints names)',
      '- Species with matching targets: ' + str(ev_ok) + ' | with differences: ' + str(len(ev_diff)) + ' | entries whose target name is shared by several species keys: ' + str(ev_amb)]
for k, a, b, w in ev_diff[:12]:
    L.append('- ' + k + ': ours ' + json.dumps(a, ensure_ascii=False) + ' vs official ' + json.dumps(b, ensure_ascii=False) + ' | ' + '; '.join(w))

# ---------- D. encounters (creator generator rules applied to a copy of our records)
METH = {'land_mons': 'Grass/Cave', 'water_mons': 'Surfing', 'rock_smash_mons': 'Rock Smash', 'hidden_mons': 'Hidden'}
meth = lambda r: (r['rod'] or 'fishing').replace('_', ' ').title() if r['method'] == 'fishing_mons' else METH.get(r['method'], r['method'])
strip = lambda b: re.sub(r'_(Morning|Day|Evening|Night)$', '', b or '')
first_label, base_species, skipped = {}, collections.defaultdict(set), collections.Counter()
ours_agg = {}
for r in recs:
    if not r.get('for_maps') or not r.get('map'):
        skipped['battle facility group'] += 1; continue
    m, lab = r['map'], strip(r['base_label'])
    if 'LeafGreen' in lab:
        skipped['LeafGreen table'] += 1; continue
    post = r.get('after_sinnoh_league')
    if not post:
        if first_label.setdefault(m, lab) != lab and 'ALTERING' not in m and 'PAL_PARK' not in m:
            skipped['not the first header for the map'] += 1; continue
    if r['species'] == 'SPECIES_NONE':
        skipped['SPECIES_NONE slot'] += 1; continue
    s_c = ccanon(r.get('species_alias_of') or r['species'])
    if post:
        if s_c in base_species[(m, r['method'])]:
            skipped['post-League species already in base table'] += 1; continue
        t = 'After Sinnoh League'
    else:
        base_species[(m, r['method'])].add(s_c)
        t = r.get('time_of_day') or 'Any'
    a = ours_agg.setdefault((s_c, m, meth(r)), [r['min_level'], r['max_level'], set()])
    a[0] = min(a[0], r['min_level']); a[1] = max(a[1], r['max_level']); a[2].add(t)
ttext = lambda ts: 'After Sinnoh League' if 'After Sinnoh League' in ts else ('' if 'Any' in ts or len(ts) >= 3 else '/'.join(sorted(ts)))
rows = [(s['k'], r) for s in sp for r in s['loc']]
off_agg = {(k, r[7], r[3]): r for k, r in rows}
ok, uk = set(off_agg), set(ours_agg)
our_maps = sorted({r['map'] for r in recs if r.get('for_maps') and r.get('map')})
off_maps = {r[7] for _, r in rows}
comp_maps = {k[1] for k in uk}
ours_by_mm = collections.defaultdict(set); ours_by_sm = collections.defaultdict(set)
for s_, m_, me_ in uk:
    ours_by_mm[(m_, me_)].add(s_); ours_by_sm[(s_, m_)].add(me_)
off_by_mm = collections.defaultdict(set); off_by_sm = collections.defaultdict(set)
for s_, m_, me_ in ok:
    off_by_mm[(m_, me_)].add(s_); off_by_sm[(s_, m_)].add(me_)
c_off = collections.defaultdict(list)
for k in sorted(ok - uk):
    s_, m_, me_ = k
    if m_ not in comp_maps: c = 'map has no comparable table in our data'
    elif (s_, m_) in ours_by_sm: c = 'same species and map, different method'
    elif (m_, me_) in ours_by_mm: c = 'our table for this map and method lacks this species'
    else: c = 'our data has no table for this map and method'
    c_off[c].append(k)
c_our = collections.defaultdict(list)
for k in sorted(uk - ok):
    s_, m_, me_ = k
    if s_ not in off_by: c = 'species not in official database (form excluded by generator)'
    elif m_ not in off_maps: c = 'map not in official database'
    elif (s_, m_) in off_by_sm: c = 'same species and map, different method'
    elif (m_, me_) in off_by_mm: c = 'official table for this map and method lacks this species'
    else: c = 'official data has no table for this map and method'
    c_our[c].append(k)
lvl = [(k, off_agg[k][4:6], ours_agg[k][:2]) for k in sorted(ok & uk) if off_agg[k][4:6] != ours_agg[k][:2]]
lc = collections.Counter('ours wider' if (a[0] <= b[0] and a[1] >= b[1]) else ('ours narrower' if (a[0] >= b[0] and a[1] <= b[1]) else 'overlapping/other') for _, b, a in lvl)
tdiff = [(k, off_agg[k][6], ttext(ours_agg[k][2])) for k in sorted(ok & uk) if off_agg[k][6] != ttext(ours_agg[k][2])]
L += ['', '## Encounters (creator rules applied to a copy of our records; our database is unchanged)',
      '- Our records: ' + str(len(recs)) + ' | skipped by the creator rules for this comparison only: ' + ', '.join(k + '=' + str(v) for k, v in skipped.most_common()),
      '- Keys (species, map, method): official ' + str(len(ok)) + ' | ours ' + str(len(uk)) + ' | common ' + str(len(ok & uk)) + ' | official-only ' + str(len(ok - uk)) + ' | ours-only ' + str(len(uk - ok))]
for c, v in sorted(c_off.items(), key=lambda x: -len(x[1])):
    L.append('- Official-only: ' + c + ': ' + str(len(v)) + ' e.g. ' + json.dumps(v[:3]))
for c, v in sorted(c_our.items(), key=lambda x: -len(x[1])):
    L.append('- Ours-only: ' + c + ': ' + str(len(v)) + ' e.g. ' + json.dumps(v[:3]))
L.append('- Level range differences: ' + str(len(lvl)) + ' (' + ', '.join(k + '=' + str(v) for k, v in lc.most_common()) + ') e.g. ' + json.dumps(lvl[:4]))
L.append('- Time text differences: ' + str(len(tdiff)) + ' e.g. ' + json.dumps(tdiff[:4]))
L.append('- Maps: ours ' + str(len(our_maps)) + ' | official ' + str(len(off_maps)) + ' | official-only ' + str(len(off_maps - set(our_maps))) + ' ' + json.dumps(sorted(off_maps - set(our_maps))[:10]) + ' | ours-only ' + str(len(set(our_maps) - off_maps)) + ' ' + json.dumps(sorted(set(our_maps) - off_maps)[:10]))

# ---------- E. map regions: creator rule, map.json field and the game's own runtime rule
secs = []
sec_file = UP / 'src/data/region_map/region_map_sections.json'
if sec_file.exists():
    secs = json.loads(sec_file.read_text(encoding='utf-8'))['map_sections']
sec_by = {s['id']: s for s in secs}
base_ids = [s['id'] for s in secs if 'region' not in s]
bidx = {s: i for i, s in enumerate(base_ids)}
def game_region(sid):
    s = sec_by.get(sid)
    if s is None: return None, 'section not defined'
    r = s.get('region')
    if r in ('johto', 'sinnoh'): return r.title(), 'section region field'
    if r: return None, 'unknown region field ' + str(r)
    if 'MAPSEC_PALLET_TOWN' in bidx and 'MAPSEC_SPECIAL_AREA' in bidx and bidx['MAPSEC_PALLET_TOWN'] <= bidx[sid] < bidx['MAPSEC_SPECIAL_AREA']:
        return 'Kanto', 'section index between MAPSEC_PALLET_TOWN and MAPSEC_SPECIAL_AREA'
    return 'Hoenn', 'engine default (GetRegionForSectionId falls back to Hoenn)'
creator = collections.defaultdict(set)
for _, r in rows: creator[r[7]].add(r[0])
loc_by = {l['id']: l for l in locdb}
norm = lambda x: 'Kanto' if x == 'Sevii Islands' else x
out, st, conflicts = [], collections.Counter(), []
for m in our_maps:
    l = loc_by.get(m) or {}
    c = next(iter(creator[m])) if m in creator else None
    mj = l.get('region')
    g, gwhy = game_region(l.get('region_map_section'))
    vals = {'creator': c, 'map_json': mj, 'game_rule': g}
    present = {k: norm(v) for k, v in vals.items() if v}
    if not present: s = 'unresolved'
    elif len(set(present.values())) == 1: s = 'all available sources agree (' + str(len(present)) + ')'
    else: s = 'conflict'
    st[s] += 1
    if s == 'conflict': conflicts.append((m, vals, l.get('display_name'), l.get('region_map_section')))
    out.append({'map': m, 'sources': vals, 'game_rule_basis': gwhy, 'status': s, 'region_by_game_rule': g,
                'display_name': l.get('display_name'), 'region_map_section': l.get('region_map_section')})
(data / 'map_regions_verified.json').write_text(json.dumps({'upstream_commit': ometa.get('pinned_commit'), 'entries': out}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
c_only = sum(1 for e in out if e['sources']['creator'] and not e['sources']['map_json'])
L += ['', '## Map regions from three sources (creator suffix rule, map.json field, game runtime rule)',
      '- Encounter maps: ' + str(len(our_maps)) + ' | status: ' + ', '.join(k + '=' + str(v) for k, v in st.most_common()),
      '- Maps with no map.json region that the creator database resolves: ' + str(c_only) + ' of ' + str(sum(1 for e in out if not e['sources']['map_json'])),
      '- Region by game runtime rule: ' + ', '.join(k + '=' + str(v) for k, v in collections.Counter(e['region_by_game_rule'] or 'none' for e in out).most_common()),
      '- Conflicts: ' + str(len(conflicts))]
for m, v, n, sid in conflicts[:25]:
    L.append('- ' + m + ' (' + str(n) + ', ' + str(sid) + '): ' + json.dumps(v))
(root / 'RECHECK_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
