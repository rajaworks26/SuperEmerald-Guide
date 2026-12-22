#!/usr/bin/env python3
"""Build the compact data the website loads (public/data/site/**) from the version-verified official database
(official_pokedex.json, regenerated from the pinned commit) plus our supplementary species, encounter and location data.
Nothing is invented: fields that were not extracted stay absent. Refuses to run unless the official database is version-verified."""
import collections, json, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
UP = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / '.upstream'
data = root / 'public' / 'data'
site = data / 'site'
rd = lambda n: json.loads((data / n).read_text(encoding='utf-8'))


def wr(rel, obj):
    p = site / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


status = rd('official_pokedex_status.json')
off, ometa = rd('official_pokedex.json'), rd('official_pokedex_meta.json')
if not status.get('eligible_for_deployment') or not ometa.get('build_matches_pinned'):
    sys.exit('official database is not version-verified; refusing to build site data')
ours = rd('pokemon.json')['species']
recs = rd('encounters.json')['records']
locdoc = rd('locations.json')
meta = rd('meta.json')
warnings = []
pretty = lambda c, p='': (c[len(p):] if p and c.startswith(p) else c).replace('_', ' ').title()

off_by = {s['k']: s for s in off['species']}
ours_by = {s['id']: s for s in ours}
moves, abil = off['moves'], off['abilities']

# ---------- species alias chain (canonical identifiers)
alias = {}
sf = UP / 'include/constants/species.h'
if sf.exists():
    for m in re.finditer(r'\b(SPECIES_\w+)\s*=\s*(SPECIES_\w+)\s*,', sf.read_text(encoding='utf-8', errors='replace')):
        alias[m.group(1)] = m.group(2)
def canon(k):
    for _ in range(10):
        if k in alias:
            k = alias[k]
    return k

# ---------- regions: the game's own runtime rule (include/regions.h GetRegionForSectionId) plus the Sevii sub-regions in src/regions.c
secs = json.loads((UP / 'src/data/region_map/region_map_sections.json').read_text(encoding='utf-8'))['map_sections']
sec_by = {s['id']: s for s in secs}
bidx = {s['id']: i for i, s in enumerate(x for x in secs if 'region' not in x)}
sevii = {}
rc = UP / 'src/regions.c'
if rc.exists():
    for m in re.finditer(r'\[(KANTO_SUBREGION_\w+)\]\s*=\s*\{([^}]*)\}', rc.read_text(encoding='utf-8', errors='replace')):
        if 'SEVII' in m.group(1):
            for sid in re.findall(r'MAPSEC_\w+', m.group(2)):
                if sid != 'MAPSEC_NONE':
                    sevii[sid] = pretty(m.group(1), 'KANTO_SUBREGION_')
def region_of(sid):
    s = sec_by.get(sid)
    if s is None:
        return None, 'section not defined in region_map_sections.json'
    if s.get('region') in ('johto', 'sinnoh'):
        return s['region'].title(), 'section region field (' + s['region'] + ')'
    if s.get('region'):
        return None, 'unknown section region ' + str(s['region'])
    if 'MAPSEC_PALLET_TOWN' in bidx and 'MAPSEC_SPECIAL_AREA' in bidx and bidx['MAPSEC_PALLET_TOWN'] <= bidx[sid] < bidx['MAPSEC_SPECIAL_AREA']:
        if sid in sevii:
            return 'Sevii Islands', 'Kanto section listed in src/regions.c ' + sevii[sid]
        return 'Kanto', 'section between MAPSEC_PALLET_TOWN and MAPSEC_SPECIAL_AREA'
    return 'Hoenn', 'engine default of GetRegionForSectionId (not a verified Hoenn assignment)'

loc_by = {l['id']: l for l in locdoc['locations']}
reg_by_map = {}
for l in locdoc['locations']:
    r, why = region_of(l.get('region_map_section'))
    mj = l.get('region')
    reg_by_map[l['id']] = {'region': r, 'basis': why, 'map_json': mj,
                           'agrees_with_map_json': None if not (r and mj) else (r == mj or (r == 'Sevii Islands' and mj == 'Kanto'))}

# ---------- form classification from the upstream source text
FLAGS_T = {'isMegaEvolution': 'Mega Evolution', 'isPrimalReversion': 'Primal Reversion', 'isUltraBurst': 'Ultra Burst', 'isGigantamax': 'Gigantamax', 'isTeraForm': 'Terastal form'}
FLAGS_S = {'isTotem': 'Totem form', 'isCosplayPikachu': 'Cosplay Pikachu', 'isCapPikachu': 'Cap Pikachu'}
cache = {}
def lines_of(f):
    if f not in cache:
        p = UP / f
        cache[f] = p.read_text(encoding='utf-8', errors='replace').splitlines() if p.exists() else []
    return cache[f]
def src_text(u):
    spans = []
    if u.get('alias'):
        d = u['alias']['defined_at']
        spans.append((d['file'], d['line_start'], d['line_end']))
    s = u.get('source') or {}
    if s.get('file'):
        spans.append((s['file'], s['line_start'], s['line_end']))
    return '\n'.join('\n'.join(lines_of(f)[a - 1:b]) for f, a, b in spans)
def form_of(u, official):
    t = src_text(u)
    for flag, label in FLAGS_T.items():
        if re.search(r'\.%s\s*=\s*(1|TRUE)' % flag, t):
            return 'transformation', label
    for flag, label in FLAGS_S.items():
        if re.search(r'\.%s\s*=\s*(1|TRUE)' % flag, t):
            return 'special', label
    if official:
        return 'regular', None
    return 'unclassified', 'Not in the official Pokedex and no transformation flag found in the source text'

# ---------- evolutions with canonical identifiers
into, frm = collections.defaultdict(list), collections.defaultdict(list)
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
for u in ours:
    o = off_by.get(u['id'])
    evs = u.get('evolutions') or []
    for i, e in enumerate(evs):
        tgt = canon(e.get('target') or '')
        label = pretty(e.get('method') or '', 'EVO_')
        disp = o['ev'][i][1] if (o and len(o['ev']) == len(evs) and o['ev'][i][0] == label) else None
        entry = {'method': e.get('method'), 'method_label': label, 'param': e.get('param'), 'param_label': disp,
                 'param_resolved': e.get('param_resolved'), 'conditions': e.get('conditions_raw')}
        into[u['id']].append(dict(entry, to=tgt))
        frm[tgt].append(dict(entry, source=u['id']))
        parent[find(u['id'])] = find(tgt)
family = collections.defaultdict(list)
for k in ours_by:
    family[find(k)].append(k)

# ---------- encounters
METH = {'land_mons': 'Grass / cave', 'water_mons': 'Surfing', 'rock_smash_mons': 'Rock Smash', 'hidden_mons': 'Hidden'}
strip = lambda b: re.sub(r'_(Morning|Day|Evening|Night)$', '', b or '')
def method_label(r):
    return (pretty(r['rod']) if r.get('rod') else 'Fishing') if r['method'] == 'fishing_mons' else METH.get(r['method'], r['method'])
first_label = {}
sp_enc = collections.defaultdict(list)
facility = collections.defaultdict(list)
tables = collections.OrderedDict()
empty_pct = collections.defaultdict(float)
for r in recs:
    if not r.get('for_maps') or not r.get('map'):
        if not r.get('empty_slot'):
            facility[r['species']].append({'group': r.get('group'), 'label': r.get('base_label'), 'method': r['method'], 'min': r['min_level'], 'max': r['max_level']})
        continue
    m, lab = r['map'], strip(r['base_label'])
    post = bool(r.get('after_sinnoh_league'))
    read, why = True, None
    if 'LeafGreen' in lab:
        read, why = False, 'LeafGreen table: the creator database lists the FireRed tables for Kanto'
    elif not post:
        if first_label.setdefault(m, lab) != lab and 'ALTERING' not in m and 'PAL_PARK' not in m:
            read, why = False, 'later header for the same map; the game reads the first header (GetMapWildMonHeaderId)'
    tk = json.dumps(r['table_key'])
    t = tables.get(tk)
    if t is None:
        t = tables[tk] = {'map': m, 'label': r['base_label'], 'method': method_label(r), 'method_key': r['method'], 'rod': r.get('rod'),
                          'tod': r.get('time_of_day') or 'Default', 'post': post, 'rate': r.get('table_encounter_rate'),
                          'read': read, 'rows': []}
        if why:
            t['why'] = why
    if r.get('empty_slot'):
        if r.get('percent') is not None:
            empty_pct[tk] += r['percent']
        continue
    row = {'k': r['species'], 'min': r['min_level'], 'max': r['max_level'], 'pct': r['percent'], 'slots': r['slots']}
    t['rows'].append(row)
    e = {'map': m, 'place': (loc_by.get(m) or {}).get('display_name'), 'region': (reg_by_map.get(m) or {}).get('region'),
         'method': t['method'], 'rod': t['rod'], 'tod': t['tod'], 'post': post, 'pct': r['percent'], 'min': r['min_level'], 'max': r['max_level'],
         'slots': r['slots'], 'rate': t['rate'], 'label': r['base_label'], 'src': (r.get('source') or {}).get('path'), 'read': read}
    if why:
        e['why'] = why
    sp_enc[r['species']].append(e)
for tk, t in tables.items():
    if empty_pct.get(tk):
        t['empty_pct'] = round(empty_pct[tk], 4)

by_map = collections.defaultdict(list)
for t in tables.values():
    by_map[t['map']].append(t)

# ---------- species output
index_rows = []
n_forms = collections.Counter()
type_diffs = []
for u in sorted(ours, key=lambda x: (x.get('natDexNumber') or 99999, x['id'])):
    k = u['id']
    o = off_by.get(k)
    st = u.get('stats') or {}
    stats = o['s'] if o else [st.get(f) for f in ['baseHP', 'baseAttack', 'baseDefense', 'baseSpAttack', 'baseSpDefense', 'baseSpeed']]
    ours_types = list(dict.fromkeys(pretty(x, 'TYPE_') for x in u.get('types', [])))
    types = o['t'] if o else ours_types
    if o and o['t'] != ours_types:
        type_diffs.append((k, ours_types, o['t']))
    fc, fnote = form_of(u, bool(o))
    n_forms[fc] += 1
    raw_ab = u.get('abilities') or []
    abl = []
    for i, a in enumerate(raw_ab[:3]):
        if a and a != 'ABILITY_NONE':
            abl.append({'k': a, 'n': (abil.get(a) or {}).get('n') or pretty(a, 'ABILITY_'), 'd': (abil.get(a) or {}).get('d') or None, 'hidden': i == 2})
    enc = sp_enc.get(k, [])
    read_enc = [e for e in enc if e['read']]
    regions = sorted({e['region'] for e in read_enc if e.get('region')})
    evo_in, evo_out = frm.get(k, []), into.get(k, [])
    acq = []
    if read_enc:
        acq.append('wild')
    if evo_in:
        acq.append('evolution')
    if fc == 'transformation':
        acq.append('battle_transformation')
    num = (o['num'] if o else u.get('natDexNumber')) or 0
    name = o['n'] if o else (u.get('name') or pretty(k, 'SPECIES_'))
    detail = {'k': k, 'n': name, 'num': num, 'official': bool(o), 'form': fc, 'form_note': fnote, 't': types, 'types_source': 'official database' if o else 'our extraction',
              's': stats, 'bst': sum(v for v in stats if isinstance(v, int)), 'abilities': abl,
              'catch': u.get('catchRate'), 'gender_raw': u.get('genderRatio_raw'), 'gender': u.get('genderRatio'), 'egg': [pretty(x, 'EGG_GROUP_') for x in (u.get('eggGroups') or [])],
              'cat': (o or {}).get('cat') or None, 'desc': (o or {}).get('desc') or None,
              'evo_from': evo_in, 'evo_to': evo_out, 'family': sorted(family[find(k)]),
              'lu': (o or {}).get('lu', []), 'tm': (o or {}).get('tm', []),
              'enc': [e for e in enc if e['read']], 'enc_unread': [e for e in enc if not e['read']], 'facility': facility.get(k, []),
              'acq': acq, 'src': u.get('source')}
    wr('species/' + k + '.json', detail)
    index_rows.append({'k': k, 'n': name, 'num': num, 't': types, 'bst': detail['bst'], 'o': 1 if o else 0, 'f': fc,
                       'ab': [a['k'] for a in abl if not a['hidden']], 'ha': [a['k'] for a in abl if a['hidden']],
                       'r': regions, 'a': acq, 'e': len(read_enc)})
wr('species_index.json', index_rows)

# ---------- moves and abilities
mv_out = {}
def clean_move_type(t):
    t = str(t or '').strip()
    m = re.fullmatch(r'(\d+)\s*>=\s*(\d+(?:\s*\+\s*\d+)?)\s*\?\s*Type\s+(\w+)\s*:\s*Type\s+(\w+)', t)
    if m:
        rhs = sum(int(x) for x in m.group(2).split('+'))
        t = m.group(3) if int(m.group(1)) >= rhs else m.group(4)
    t = re.sub(r'^Type\s+', '', t)
    return 'Normal' if t == 'Mystery' else t
cat_names = {'Phys': 'Physical', 'Spec': 'Special', 'Stat': 'Status'}
lu_by, tm_by = collections.defaultdict(list), collections.defaultdict(list)
for s in off['species']:
    for lv, mk in s['lu']:
        lu_by[mk].append([s['k'], lv])
    for mk in s['tm']:
        tm_by[mk].append(s['k'])
for mk, v in moves.items():
    mv_out[mk] = {'n': v['n'], 't': clean_move_type(v['t']), 'c': cat_names.get(v['c'], v['c']), 'p': v['p'], 'a': v['a'], 'lu': len(lu_by.get(mk, [])), 'tm': len(tm_by.get(mk, []))}
    wr('moves/' + mk + '.json', {'lu': sorted(lu_by.get(mk, []), key=lambda x: (x[1], x[0])), 'tm': sorted(tm_by.get(mk, []))})
wr('moves.json', mv_out)
ab_out = {k: {'n': v['n'], 'd': v.get('d') or None, 'normal': [], 'hidden': []} for k, v in abil.items()}
for row, u in zip(index_rows, [ours_by[r['k']] for r in index_rows]):
    raw = (u.get('abilities') or [])[:3]
    for i, a in enumerate(raw):
        if a and a != 'ABILITY_NONE':
            ab_out.setdefault(a, {'n': pretty(a, 'ABILITY_'), 'd': None, 'normal': [], 'hidden': []})['hidden' if i == 2 else 'normal'].append(row['k'])
wr('abilities.json', ab_out)

# ---------- locations
order = ['Hoenn', 'Kanto', 'Sevii Islands', 'Johto', 'Sinnoh']
loc_rows = []
for l in locdoc['locations']:
    rg = reg_by_map.get(l['id']) or {}
    ts = [t for t in by_map.get(l['id'], [])]
    loc_rows.append({'id': l['id'], 'n': l.get('display_name'), 'region': rg.get('region'), 'cat': l.get('category'), 'floor': l.get('floor_number'),
                     'sec': l.get('region_map_section'), 'grp': l.get('map_group'), 'tables': len(ts), 'read': sum(1 for t in ts if t['read'])})
wr('locations.json', {'regions': order, 'locations': loc_rows})
for mid, ts in by_map.items():
    l = loc_by.get(mid) or {}
    wr('locations/' + mid + '.json', {'id': mid, 'n': l.get('display_name'), 'cat': l.get('category'), 'floor': l.get('floor_number'),
                                        'sec': l.get('region_map_section'), 'folder': l.get('folder'), 'region': reg_by_map.get(mid), 'source': l.get('source'), 'tables': ts})
names = {k: v['n'] for k, v in ((r['k'], r) for r in index_rows)}
wr('names.json', {r['k']: r['n'] for r in index_rows})

info = {'upstream_commit': meta.get('upstream_commit'), 'upstream_commit_date': meta.get('upstream_commit_date'), 'build_id': ometa.get('build_id'),
        'counts': {'species': len(index_rows), 'official_species': len(off_by), 'forms': dict(n_forms), 'moves': len(mv_out), 'abilities': len(ab_out),
                   'maps': len(loc_rows), 'maps_with_tables': len(by_map), 'tables': len(tables), 'tables_read': sum(1 for t in tables.values() if t['read'])},
        'official_species_missing_from_ours': sorted(set(off_by) - set(ours_by))[:20]}
wr('index.json', info)
L = ['# Site Data Report', '', '- Build identifier: ' + str(ometa.get('build_id')) + ' (matches pinned commit)', '- Counts: ' + json.dumps(info['counts']),
     '- Species types where our extraction differs from the official database (official used): ' + str(len(type_diffs)) + ' ' + json.dumps(type_diffs[:8]),
     '- Maps by region (all maps): ' + json.dumps(dict(collections.Counter(r['region'] or 'unresolved' for r in loc_rows))),
     '- Maps with encounter tables by region: ' + json.dumps(dict(collections.Counter(r['region'] or 'unresolved' for r in loc_rows if r['tables']))),
     '- Region conflicts with map.json: ' + json.dumps([(k, v['region'], v['map_json']) for k, v in reg_by_map.items() if v['agrees_with_map_json'] is False][:10]),
     '- Sevii sections found in src/regions.c: ' + str(len(sevii))]
(root / 'SITE_DATA_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
