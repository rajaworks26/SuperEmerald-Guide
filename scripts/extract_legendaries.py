import collections, json, re, sys
import extract_tms as T
root, UP, site, rd = T.root, T.UP, T.site, T.rd
DOC = root / 'docs' / 'reference' / 'super-emerald-legendary-and-static-encounters.md'
REGIONS = ['Hoenn', 'Johto', 'Kanto', 'Sevii Islands', 'Sinnoh']
EXPECT = {'Hoenn': 24, 'Johto': 23, 'Kanto': 21, 'Sevii Islands': 21, 'Sinnoh': 30, 'Roaming': 6}
OTHER_STATIC = {'Electrode', 'Voltorb', 'Kecleon', 'Sudowoodo', 'Lapras', 'Marowak', 'Drifloon', 'Rotom', 'Spiritomb'}
MYTHICAL = {'Mew', 'Celebi', 'Jirachi', 'Deoxys', 'Diancie', 'Hoopa', 'Volcanion', 'Victini', 'Keldeo', 'Meloetta', 'Manaphy', 'Shaymin', 'Darkrai', 'Arceus', 'Magearna', 'Marshadow', 'Zeraora', 'Meltan', 'Melmetal', 'Zarude', 'Pecharunt'}
KEY_ITEMS = ['Silver Wing', 'Rainbow Wing', 'Mystic Ticket', 'Aurora Ticket', 'Eon Ticket', 'Old Sea Map', 'Odd Keystone', 'Devon Scope', 'Wailmer Pail', 'GS Ball']
norm = lambda s: re.sub('[^a-z0-9]', '', s.lower())
errors, notes = [], collections.defaultdict(list)
need = lambda c, m: None if c else errors.append(m)

text = DOC.read_text(encoding='utf-8')
dm = re.search('/commit/([0-9a-f]{40})', text)
doc_commit = dm.group(1) if dm else None
lock = dict((ln.split('=', 1) for ln in (root / 'upstream.lock').read_text(encoding='utf-8').split() if '=' in ln))
need(doc_commit and lock.get('commit') == doc_commit, 'upstream.lock (%s) does not match the creator document commit (%s)' % (lock.get('commit'), doc_commit))

ROW = re.compile(r'^\|\s*(.+?)\s*\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*(.*?)\s*\|\s*\[(?:Script|Source)\]\(([^)]+)\)\s*\|$')
recs, region = [], None
for ln in text.splitlines():
    h = re.match(r'^##\s+(.+?)\s*$', ln)
    if h:
        region = 'Roaming' if h.group(1).startswith('Roaming') else h.group(1) if h.group(1) in REGIONS else None
        continue
    if region and ln.startswith('|') and not ln.startswith('|---') and not ln.startswith('| Pok'):
        m = ROW.match(ln)
        if not m:
            errors.append('unparsed table row: ' + ln[:80])
            continue
        um = re.search(r'/blob/([0-9a-f]{40})/(.+?)#L(\d+)', m.group(5))
        recs.append({'sec': region, 'name': m.group(1), 'level': int(m.group(2)), 'where': m.group(3), 'cell': m.group(4), 'url': m.group(5), 'sha': um.group(1) if um else None, 'path': um.group(2) if um else None, 'line': int(um.group(3)) if um else None})
by_sec = collections.Counter(r['sec'] for r in recs)
for k, v in EXPECT.items():
    need(by_sec.get(k) == v, 'creator document records for %s: %s, expected %d' % (k, by_sec.get(k), v))
need(len(recs) == 125, 'creator document records: %d, expected 125' % len(recs))

names = rd(site / 'names.json')
# Resolve the game's enum aliases before matching against the site form IDs.
aliases = dict(re.findall(r'^\s*(SPECIES_\w+)\s*=\s*(SPECIES_\w+)\s*,',
                          (UP / 'include/constants/species.h').read_text(encoding='utf-8'), re.M))

def canonical(key):
    seen = set()
    while key not in names and key in aliases and key not in seen:
        seen.add(key)
        key = aliases[key]
    return key

items = rd(site / 'items.json') if (site / 'items.json').exists() else []
item_key = {norm(i['n']): i['k'] for i in items}
by_norm = collections.defaultdict(list)
for k_, n_ in names.items():
    by_norm[norm(n_)].append(k_)

def pnorm(x):
    return re.sub('[^a-z0-9]', '', x.lower().replace('mt.', 'mount').replace('mt ', 'mount '))
place_idx = collections.defaultdict(list)
for pid_, p_ in T.places.items():
    place_idx[(p_.get('region'), pnorm(p_.get('n') or ''))].append(pid_)

def name_variants(place, sub):
    out = []
    def add(x):
        x = x.strip()
        if x and x not in out:
            out.append(x)
    add(place)
    p1 = re.sub(r'\s+B?\d+F$', '', place)
    add(p1)
    add(re.sub(r'(?i)\s+(?:(?:lower|inner|upper)\s+)?(?:summit|roof|interior|entrance|chamber)$', '', p1))
    for part in re.split(r',\s*', sub):
        add(part)
    return out

def resolve_place(region, place, sub):
    for v in name_variants(place, sub):
        ids = place_idx.get((region, pnorm(v)), [])
        if len(ids) == 1:
            return ids[0], ('name' if v == place else 'parent'), None
        if len(ids) > 1:
            return None, None, 'ambiguous: %d places named %s in %s' % (len(ids), v, region)
    return None, None, 'no location named %s in %s' % (' / '.join(name_variants(place, sub)), region)

def read_src(path):
    p = UP / path
    return p.read_text(encoding='utf-8', errors='replace').splitlines() if p.exists() else None
cache = {}
LABEL = re.compile(r'^[A-Za-z_]\w*::?\s*$')

def block_of(r):
    if r['path'] not in cache:
        cache[r['path']] = read_src(r['path'])
    ls = cache[r['path']]
    if ls is None:
        return None
    i = min(max(r['line'] - 1, 0), len(ls) - 1)
    if r['path'].endswith('.c'):
        return '\n'.join(ls[max(0, i - 12):i + 13])
    s = i
    while s > 0 and not LABEL.match(ls[s]):
        s -= 1
    e = i + 1
    while e < len(ls) and not LABEL.match(ls[e]):
        e += 1
    return '\n'.join(ls[s:e])

def facts(b):
    return {
        'battles': [{'species': m.group(1), 'level': int(m.group(2)) if m.group(2).isdigit() else m.group(2), 'item': m.group(3)} for m in re.finditer(r'(?:setwildbattle|seteventmon)\s+(SPECIES_\w+)\s*,\s*(\w+)(?:\s*,\s*(ITEM_\w+))?', b)],
        'species': sorted(set(re.findall(r'SPECIES_\w+', b))),
        'flag_checks': sorted({(m.group(1), m.group(2)) for m in re.finditer(r'(?:goto|call)_if_(set|unset)\s+(FLAG_\w+)', b)}),
        'var_checks': sorted({(m.group(1), m.group(2), m.group(3)) for m in re.finditer(r'(?:goto|call)_if_(eq|ne|lt|le|gt|ge)\s+(VAR_\w+)\s*,\s*(\w+)', b)}),
        'flags_set': sorted(set(re.findall(r'setflag\s+(FLAG_\w+)', b))),
        'flags_cleared': sorted(set(re.findall(r'clearflag\s+(FLAG_\w+)', b))),
        'items': sorted(set(re.findall(r'(?:checkitem\w*|removeitem|giveitem\w*)\s+(ITEM_\w+)', b))),
        'outcomes': sorted(set(re.findall(r'B_OUTCOME_\w+', b)))}

def split_loc(w):
    var = re.search(r'\(([^)]*(?:map|variant)[^)]*)\)', w, re.I)
    base = re.sub(r'\s*\([^)]*(?:map|variant)[^)]*\)', '', w).strip()
    parts = [p.strip() for p in base.split(',')]
    place, sub = parts[0], ', '.join(parts[1:])
    mm = re.match(r'^(.+?)\s+(summit|lower chamber|interior|B\d+F|\d+F)$', place)
    return base, place, sub, var.group(1) if var else None

def league_of(c):
    out = []
    for m in re.finditer(r'(Hoenn|Johto|Sinnoh) League', c):
        out.append({'kind': 'league', 'region': m.group(1)})
    for m in re.finditer(r'(Kanto|Hoenn) Champion', c):
        out.append({'kind': 'champion', 'region': m.group(1)})
    if 'four Sevii trials' in c:
        out.append({'kind': 'sevii_expedition'})
    return out

def items_in(c):
    found = []
    for n_ in sorted(KEY_ITEMS, key=len, reverse=True):
        if n_.lower() in c.lower():
            found.append({'name': n_, 'key': item_key.get(norm(n_))})
    return found

blocks = {}
out = []
for idx, r in enumerate(recs):
    b = block_of(r)
    need(b is not None, 'source file missing at the pinned commit: %s (%s)' % (r['path'], r['name']))
    f = facts(b) if b else None
    base, place, sub, var = split_loc(r['where'])
    disp = re.sub(r'\s*\(.*?\)', '', r['name']).strip()
    cands = [norm(disp)]
    if disp.startswith('Galarian '):
        bn = disp[9:]
        cands += [norm(bn + 'galarian'), norm('galarian' + bn), norm(bn + 'galar')]
    nk = [k for c in cands for k in by_norm.get(c, [])]
    sk = {canonical(k) for k in f['species']} if f else set()
    pick, how = None, None
    if set(nk) & sk:
        pick, how = sorted(set(nk) & sk)[0], 'name+script'
    elif len(set(nk)) == 1:
        pick, how = nk[0], 'name'
    elif len(sk) == 1:
        pick, how = sorted(sk)[0], 'script'
    need(pick is not None, 'species not resolved: %s' % r['name'])
    if how == 'script':
        notes['species taken from the script (name not found in the Pokedex)'].append(r['name'])
    if pick and pick not in names:
        errors.append('species missing from the Pokedex: %s' % pick)
    bm = [x for x in (f['battles'] if f else []) if canonical(x['species']) == pick]
    lv = [x['level'] for x in bm]
    lvl_state = 'verified' if r['level'] in lv else 'differs' if lv else 'not in script'
    if lvl_state == 'differs':
        notes['level differs between the creator document and the script block'].append('%s: document %d, script %s' % (r['name'], r['level'], lv))
    cell = r['cell']
    mp = re.match(r'data/maps/([^/]+)/', r['path'] or '')
    mid = T.map_id.get(mp.group(1)) if mp else None
    w = T.where(mid) if mid else {}
    old_link = w.get('link') if w else None
    link, link_how, link_why = None, None, None
    if r['sec'] == 'Roaming':
        link_why = 'roaming (no verified release location)'
    else:
        nm_link, nm_how, link_why = resolve_place(r['sec'], place, sub)
        agree = old_link in T.places and pnorm(T.places[old_link].get('n') or '') in {pnorm(v) for v in name_variants(place, sub)}
        if nm_link:
            link, link_how = nm_link, nm_how
            if old_link and old_link != nm_link:
                notes['map-derived link replaced by the document location'].append('%s: %s -> %s' % (r['name'], old_link, nm_link))
        elif old_link and agree:
            link, link_how, link_why = old_link, 'map', None
        elif old_link:
            notes['map-derived link ignored (place differs from the document)'].append('%s: document %s, map place %s' % (r['name'], place, T.places.get(old_link, {}).get('n')))
    coords = [[int(a), int(c)] for a, c in re.findall(r'\((\d+),\s*(\d+)\)', cell)]
    short = re.sub(r'\s*\(.*?\)', '', r['name'])
    tab = 'roaming' if r['sec'] == 'Roaming' else 'static' if short in OTHER_STATIC else 'legendary'
    rec = {'id': '%s-%s-%d' % (norm(r['sec']), norm(r['name']), idx), 'region': r['sec'] if r['sec'] != 'Roaming' else r['where'], 'sec': r['sec'], 'species': pick, 'name': r['name'], 'level': r['level'], 'tab': tab, 'mythical': short in MYTHICAL,
           'where': base, 'place': place, 'sub': sub, 'variant': var, 'link': link, 'link_how': link_how, 'link_why': link_why, 'old_link': old_link, 'map': mid, 'coords': coords,
           'req': {'text': cell, 'known': bool(cell.strip()), 'gates': league_of(cell), 'items': items_in(cell)},
           'held': sorted({x['item'] for x in bm if x['item']}), 'level_check': lvl_state,
           'src': {'path': r['path'], 'line': r['line'], 'url': r['url'], 'species_by': how, 'facts': f}}
    out.append(rec)

for r in out:
    for it in r['req']['items']:
        if not it['key']:
            notes['required item not found in the item data'].append('%s: %s' % (r['name'], it['name']))
    if not r['req']['known']:
        notes['empty requirement cell (not treated as no requirement)'].append('%s, %s' % (r['name'], r['where']))
need(not any('iceberg' in r['where'].lower() for r in out), 'an Iceberg Ruins record is present')

def fn_body(path, name):
    p = UP / path
    if not p.exists():
        return None
    s = p.read_text(encoding='utf-8', errors='replace')
    m = re.search(r'\b%s\s*\([^)]*\)\s*\{' % name, s)
    if not m:
        return None
    d, j = 0, m.end() - 1
    while j < len(s):
        d += (s[j] == '{') - (s[j] == '}')
        if d == 0:
            break
        j += 1
    return s[m.end():j]
respawn = fn_body('src/se_zquest.c', 'SE_LetLastTalkedLegendReturn')
hide = fn_body('src/se_zquest.c', 'SE_ShouldHideLegend')
notes['respawn function'].append('SE_LetLastTalkedLegendReturn %s in src/se_zquest.c' % ('found' if respawn else 'not found'))
notes['hide function'].append('SE_ShouldHideLegend %s in src/se_zquest.c' % ('found' if hide else 'not found'))
for r in out:
    rf = set(re.findall(r'FLAG_\w+', respawn or ''))
    sf = r['src']['facts'] or {}
    shared = sorted(rf & (set(sf.get('flags_set', [])) | {f for _, f in sf.get('flag_checks', [])}))
    r['respawn'] = {'verified': False, 'shared_flags': shared}
    r['hide_gate'] = [ln.strip() for ln in (hide or '').splitlines() if r['species'] and r['species'] in ln][:6]

obsolete = []
pg = (UP / 'data/scripts/se_postgame.inc')
if pg.exists():
    pt = pg.read_text(encoding='utf-8', errors='replace')
    allt = ''.join(p.read_text(encoding='utf-8', errors='replace') for p in list((UP / 'data').rglob('*.inc')) + list((UP / 'data/maps').rglob('map.json')) if p.is_file())
    for m in re.finditer(r'^(\w+)::?\s*$', pt, re.M):
        e = pt.find('\nend', m.end())
        body = pt[m.end():e if e > 0 else len(pt)]
        sp = re.search(r'setwildbattle\s+(SPECIES_(?:REGIELEKI|REGIDRAGO|REGIGIGAS))\s*,\s*(\d+)', body)
        if sp:
            obsolete.append((m.group(1), sp.group(1), sp.group(2), allt.count(m.group(1)) - 1))
iceberg_map = UP / 'data/maps/IcebergRuins_sinnoh/map.json'
iceberg_regice = iceberg_map.exists() and 'REGICE' in iceberg_map.read_text(encoding='utf-8', errors='replace').upper()

groups, gidx = [], {}
for r in out:
    base_key = (r['species'], norm(r['where']))
    if r['variant'] and base_key in gidx:
        g = groups[gidx[base_key]]
        g['variants'].append(r['id'])
        r['shown'] = False
        r['group'] = g['id']
        g['variant_levels'].append(r['level'])
        continue
    g = {'id': 'g-' + r['id'], 'rec': r['id'], 'variants': [], 'variant_levels': []}
    gidx.setdefault(base_key, len(groups))
    groups.append(g)
    r['shown'] = True
    r['group'] = g['id']
rid = {r['id']: r for r in out}
for g in groups:
    p = rid[g['rec']]
    g['shared_outcome'] = all(l == p['level'] for l in g['variant_levels']) if g['variants'] else None
    if g['variants']:
        notes['duplicate map variants folded into one displayed encounter'].append('%s at %s: %d extra, level %s, shared level outcome %s' % (p['name'], p['where'], len(g['variants']), g['variant_levels'], g['shared_outcome']))

shown = [r for r in out if r['shown']]
tabs = collections.Counter(r['tab'] for r in shown)
res_ok = sum(1 for r in out if r['level_check'] == 'verified')
need(len(shown) + sum(len(g['variants']) for g in groups) == 125, 'record reconciliation failed')
need(tabs['roaming'] == 6, 'roaming records shown: %d' % tabs['roaming'])
for k in ('Lugia', 'Ho-Oh', 'Mew', 'Mewtwo', 'Rayquaza', 'Deoxys', 'Jirachi', 'Latias', 'Latios', 'Solgaleo', 'Lunala', 'Kubfu', 'Regice', 'Regieleki', 'Regidrago', 'Regigigas', 'Raikou', 'Entei', 'Mesprit', 'Cresselia'):
    need(any(re.sub(r'\s*\(.*?\)', '', r['name']) == k for r in out), 'required record missing: ' + k)


# Give every non-roaming encounter a location page, including places with no wild tables.
places_file = rd(site / 'places.json')
place_rows = places_file['places']
place_by_id = {p['id']: p for p in place_rows}

def special_parent(place, sub):
    place, sub = place.strip(), sub.strip()
    m = re.match(r'^(.+?)\s+(B?\d+F|lower chamber|upper chamber|inner chamber|summit|forest)$', place, re.I)
    if m:
        return m.group(1), ', '.join([x for x in [m.group(2), sub] if x])
    return place, sub

def find_existing_place(region, name):
    ids = place_idx.get((region, pnorm(name)), [])
    return ids[0] if len(ids) == 1 else None

special_places = []
for r in shown:
    if r['tab'] == 'roaming' or r['link']:
        continue
    parent, sub = special_parent(r['place'], r['sub'])
    existing = None
    if parent == 'Route 28':
        ids = [pid for (reg, nm), vals in place_idx.items() if nm == pnorm(parent) for pid in vals]
        existing = ids[0] if len(ids) == 1 else None
    elif parent == 'Indigo Plateau Victory Road':
        existing = find_existing_place('Kanto', 'Victory Road')
        parent, sub = 'Victory Road', ', '.join([x for x in ['Indigo Plateau', sub] if x])
    if existing:
        r['place'], r['sub'], r['link'], r['link_how'], r['link_why'] = parent, sub, existing, 'parent', None
        continue
    slug = re.sub('[^a-z0-9]+', '-', (r['region'] + ' ' + parent).lower()).strip('-')
    base_slug, i = slug, 2
    while slug in place_by_id and (place_by_id[slug].get('region') != r['region'] or pnorm(place_by_id[slug].get('n') or '') != pnorm(parent)):
        slug, i = base_slug + '-' + str(i), i + 1
    if slug not in place_by_id:
        row = {'id': slug, 'n': parent, 'region': r['region'], 'cat': 'Special encounter', 'sp': 0, 'areas': 0}
        place_rows.append(row)
        place_by_id[slug] = row
        T.places[slug] = row
        place_idx[(r['region'], pnorm(parent))].append(slug)
        special_places.append(row)
        (site / 'places').mkdir(parents=True, exist_ok=True)
        (site / 'places' / (slug + '.json')).write_text(json.dumps({'id': slug, 'n': parent, 'region': r['region'], 'cat': 'Special encounter', 'summary': [], 'areas': [], 'note': 'No wild Pokémon are listed here. This page is included for its legendary or static encounter.'}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    r['place'], r['sub'], r['link'], r['link_how'], r['link_why'] = parent, sub, slug, 'special', None
if special_places:
    order = places_file.get('regions') or REGIONS
    place_rows.sort(key=lambda p: (order.index(p['region']) if p['region'] in order else 99, p['n']))
    places_file['places'] = place_rows
    (site / 'places.json').write_text(json.dumps(places_file, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    notes['special encounter location pages created'].extend('%s (%s)' % (p['n'], p['region']) for p in special_places)


for r in shown:
    if r['link']:
        need(r['link'] in T.places, 'broken location link: %s -> %s' % (r['name'], r['link']))
        pr_ = T.places.get(r['link'], {})
        if pr_.get('region') != r['sec']:
            notes['linked place in a different region'].append('%s: %s is in %s' % (r['name'], pr_.get('n'), pr_.get('region')))
need(all((r['link'] for r in shown if r['tab'] != 'roaming')), 'a non-roaming encounter has no location link')
seen_dup = collections.Counter((r['species'], r['sec'], r['place'], r['sub'], r['level'], r['req']['text']) for r in shown)
for k_, c_ in seen_dup.items():
    need(c_ == 1, 'duplicate displayed encounter: %s' % (k_,))
site.mkdir(parents=True, exist_ok=True)
pub = []
for g in groups:
    r = rid[g['rec']]
    pub.append({k: r[k] for k in ('id', 'species', 'level', 'tab', 'mythical', 'place', 'sub', 'link', 'coords', 'held')} | {'region': r['region'], 'req': r['req'], 'how': r['req']['text'], 'name': r['name'], 'variants': len(g['variants'])})
by_place = collections.defaultdict(list)
for x in pub:
    if x['link']:
        by_place[x['link']].append(x['id'])
for r in shown:
    if r['link']:
        need(r['id'] in by_place[r['link']], 'missing reverse association: %s' % r['name'])
sh_ = next((r for r in shown if re.sub(r'\s*\(.*?\)', '', r['name']) == 'Shaymin'), None)
en_ = next((r for r in shown if re.sub(r'\s*\(.*?\)', '', r['name']) == 'Enamorus'), None)
need(sh_ and en_ and sh_['link'] and sh_['link'] == en_['link'], 'Route 224 does not link both Shaymin and Enamorus')
route224 = sorted(re.sub(r'\s*\(.*?\)', '', rid[i]['name']) for i in by_place.get(sh_['link'] if sh_ else '', []))
before_n = sum(1 for r in shown if r['old_link'])
after_n = sum(1 for r in shown if r['link'])
idx_rows = rd(site / 'species_index.json')
fidx = rd(site / 'form_index.json') if (site / 'form_index.json').exists() else {}
grp_of = lambda k: fidx.get(k, {}).get('base', k)
idx_keys = {r_['k'] for r_ in idx_rows}
for r in shown:
    need(grp_of(r['species']) in idx_keys, 'encounter species has no Pokedex entry: %s (%s)' % (r['name'], r['species']))
lg_groups = {grp_of(r['species']) for r in shown}
doc_before = sum(1 for r_ in idx_rows if r_['a'])
doc_after = sum(1 for r_ in idx_rows if r_['a'] or r_['k'] in lg_groups)
newly = sorted(r_['dn'] for r_ in idx_rows if not r_['a'] and r_['k'] in lg_groups)
unres = ['%s (%s): %s' % (r['name'], r['where'], r['link_why']) for r in shown if not r['link']]
(site / 'legendaries.json').write_text(json.dumps({'upstream': doc_commit, 'counts': dict(tabs), 'encounters': pub}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
(root / 'logs').mkdir(exist_ok=True)
(root / 'logs' / 'legendaries_audit.json').write_text(json.dumps({'records': out, 'groups': groups, 'obsolete_scripts': obsolete}, ensure_ascii=False, indent=1, default=list), encoding='utf-8')

L = ['# Legendary and Static Encounters Report', '', '## Source', '- Creator document commit: %s; upstream.lock commit: %s' % (doc_commit, lock.get('commit')),
     '- Creator document records parsed: %d (by region: %s)' % (len(recs), dict(by_sec)),
     '- Unique species and forms: %d' % len({r['species'] for r in out}),
     '- Displayed encounters: %d (tabs: %s); folded map variants: %d' % (len(shown), dict(tabs), sum(len(g['variants']) for g in groups)),
     '- Legendary and mythical: %d (mythical %d); other static: %d; roaming: %d' % (tabs['legendary'], sum(r['mythical'] for r in shown if r['tab'] == 'legendary'), tabs['static'], tabs['roaming']),
     '- Levels verified against the script: %d; differing: %d; not present in the script block: %d' % (res_ok, sum(r['level_check'] == 'differs' for r in out), sum(r['level_check'] == 'not in script' for r in out)),
     '- Requirements with a creator statement: %d; empty cells kept as unresolved: %d' % (sum(r['req']['known'] for r in out), sum(not r['req']['known'] for r in out)),
     '- Species resolved by name and script: %d; name only: %d; script only: %d' % tuple(sum(r['src']['species_by'] == k for r in out) for k in ('name+script', 'name', 'script')),
     '- Respawn: SE_LetLastTalkedLegendReturn %s; records sharing a flag with it: %s; none shown until verified' % ('found' if respawn else 'not found', [r['name'] for r in out if r['respawn']['shared_flags']]),
     '- Iceberg Ruins map mentions Regice: %s (no Iceberg Ruins record is included)' % iceberg_regice,
     '- Older shared scripts for Regieleki, Regidrago and Regigigas (label, species, level, other references): %s' % json.dumps(obsolete)]
L += ['', '## Location links', '- Displayed encounters linked to a location page: before %d, after %d of %d (map-derived: %d, document name: %d, parent location: %d)' % (before_n, after_n, len(shown), sum(r['link_how'] == 'map' for r in shown), sum(r['link_how'] == 'name' for r in shown), sum(r['link_how'] == 'parent' for r in shown) + sum(r['link_how'] == 'special' for r in shown)),
      '- Route 224 page lists: %s' % route224, '- Unresolved (%d):' % len(unres)] + ['  - ' + u for u in unres]
L += ['', '## Pokedex acquisition labels', '- Pokedex entries: %d; with a documented acquisition before the encounter list: %d; after: %d' % (len(idx_rows), doc_before, doc_after), '- Entries still without any documented acquisition: before %d, after %d' % (len(idx_rows) - doc_before, len(idx_rows) - doc_after), '- Entries newly marked as legendary or static (%d): %s' % (len(newly), ', '.join(newly))]
for k, v in sorted(notes.items()):
    L += ['', '## ' + k[0].upper() + k[1:] + ' (%d)' % len(v)] + ['- ' + x for x in v[:80]]
L += ['', '## Verification examples']
for k in ('Lugia', 'Ho-Oh', 'Mew', 'Mewtwo', 'Rayquaza', 'Deoxys', 'Jirachi', 'Latias', 'Latios', 'Solgaleo', 'Lunala', 'Kubfu', 'Regice', 'Regieleki', 'Regidrago', 'Regigigas', 'Raikou', 'Entei', 'Mesprit', 'Cresselia'):
    for r in out:
        if re.sub(r'\s*\(.*?\)', '', r['name']) == k:
            L.append('- %s | %s | level %d (%s) | %s | %s | requirement: %s | held %s | script flags %s' % (r['name'], r['region'], r['level'], r['level_check'], r['where'], r['species'], r['req']['text'] or 'none stated', r['held'], (r['src']['facts'] or {}).get('flag_checks')))
L += ['', '## Validation', '- Errors: %d' % len(errors)] + ['- ' + e for e in errors[:60]]
(root / 'LEGENDARY_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
sys.exit(1 if errors else 0)
