import collections, json, os, pathlib, re, sys, unicodedata
root = pathlib.Path(__file__).resolve().parent.parent
UP = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / '.upstream'
site = root / 'public' / 'data' / 'site'
rd = lambda p: json.loads(p.read_text(encoding='utf-8'))

def wr(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
warnings = []
index = rd(site / 'species_index.json')
info = rd(site / 'index.json')
details = {r['k']: rd(site / 'species' / (r['k'] + '.json')) for r in index}
FLAGS_T = {'isMegaEvolution': 'Mega Evolution', 'isPrimalReversion': 'Primal Reversion', 'isUltraBurst': 'Ultra Burst', 'isGigantamax': 'Gigantamax', 'isTeraForm': 'Terastal form'}
FLAGS_S = {'isTotem': 'Totem form', 'isCosplayPikachu': 'Cosplay Pikachu', 'isCapPikachu': 'Cap Pikachu'}
_lines = {}

def lines_of(path):
    if path not in _lines:
        _lines[path] = path.read_text(encoding='utf-8', errors='replace').splitlines() if path.exists() else []
    return _lines[path]

def split_args(s):
    out, depth, cur, q = ([], 0, '', False)
    for c in s:
        if c == '"':
            q = not q
        if not q and c in '([{':
            depth += 1
        if not q and c in ')]}':
            depth -= 1
        if c == ',' and depth == 0 and (not q):
            out.append(cur.strip())
            cur = ''
        else:
            cur += c
    if cur.strip():
        out.append(cur.strip())
    return out

def find_define(name, rel):
    base = UP / rel
    for path in [base] + sorted(base.parent.glob('*.h')):
        ls = lines_of(path)
        for i, line in enumerate(ls):
            m = re.match('\\s*#\\s*define\\s+%s\\s*\\(([^)]*)\\)' % re.escape(name), line)
            if m:
                body = [line]
                while body[-1].rstrip().endswith('\\') and i + len(body) < len(ls):
                    body.append(ls[i + len(body)])
                return ([p.strip() for p in m.group(1).split(',')], '\n'.join(body))
    return None

def macro_flag(src):
    if not isinstance(src, dict) or not src.get('file'):
        return None
    text = '\n'.join(lines_of(UP / src['file'])[src['line_start'] - 1:src['line_end']])
    m = re.search('\\]\\s*=\\s*([A-Za-z_]\\w*)\\s*\\(', text)
    if not m:
        return None
    i, depth, j = (m.end(), 1, m.end())
    while j < len(text) and depth:
        depth += (text[j] == '(') - (text[j] == ')')
        j += 1
    args = split_args(text[i:j - 1])
    d = find_define(m.group(1), src['file'])
    if not d:
        return None
    params, body = d
    for table in (FLAGS_T, FLAGS_S):
        for flag, label in table.items():
            mm = re.search('\\.%s\\s*=\\s*(\\w+)' % flag, body)
            if not mm:
                continue
            val = mm.group(1)
            if val in params:
                idx = params.index(val)
                val = args[idx] if idx < len(args) else ''
            if val in ('TRUE', '1'):
                return ('transformation' if table is FLAGS_T else 'special', label)
    return None
reclassified = []
for k, d in details.items():
    if d.get('form') == 'unclassified':
        hit = macro_flag(d.get('src'))
        if hit:
            d['form'], d['form_note'] = hit
            if d['form'] == 'transformation' and 'battle_transformation' not in d['acq']:
                d['acq'].append('battle_transformation')
            reclassified.append(k)
WORD = {'Mega Evolution': ('Mega', 'MEGA'), 'Gigantamax': ('Gigantamax', 'GMAX'), 'Primal Reversion': ('Primal', 'PRIMAL'), 'Ultra Burst': ('Ultra', 'ULTRA'), 'Terastal form': ('Terastal', 'TERA'), 'Totem form': ('Totem', 'TOTEM')}
REGION = {'ALOLA': 'Alolan', 'GALAR': 'Galarian', 'HISUI': 'Hisuian', 'PALDEA': 'Paldean'}
SPECIAL = {'M': 'Male', 'F': 'Female'}

def title(toks, gender=False):
    return ' '.join(((SPECIAL.get(t, t) if gender else t) if len(t) <= 1 else t.capitalize() for t in toks))
groups = collections.defaultdict(list)
for k, d in details.items():
    if d.get('num'):
        groups[d['num']].append(k)
suffix = {}
for num, ks in groups.items():
    toks = [kk[len('SPECIES_'):].split('_') for kk in ks]
    pre = os.path.commonprefix(toks) if len(ks) > 1 else None
    for kk, t in zip(ks, toks):
        suffix[kk] = t[len(pre):] if pre else None
gender_nums = set()
for num, ks in groups.items():
    singles = {suffix[kk][0] for kk in ks if suffix.get(kk) and len(suffix[kk]) == 1 and (len(suffix[kk][0]) == 1)}
    if singles and singles <= {'M', 'F'}:
        gender_nums.add(num)

def display(k, d, full=False):
    n, rest = (d['n'], suffix.get(k))
    if not rest:
        return n
    if full:
        return n + ' (' + title(rest, d.get('num') in gender_nums) + ')'
    words, rest = ([], list(rest))
    word = WORD.get(d.get('form_note') or '')
    if word and d.get('form') in ('transformation', 'special'):
        words.append(word[0])
        if word[1] in rest:
            rest.remove(word[1])
    for t in list(rest):
        if t in REGION:
            words.append(REGION[t])
            rest.remove(t)
    words = [w for w in words if not n.lower().startswith(w.lower())]
    out = ' '.join(words + [n])
    if words[:1] == ['Mega'] and rest and all((t in ('X', 'Y', 'Z') for t in rest)):
        return out + ' ' + ' '.join(rest)
    return out + (' (' + title(rest, d.get('num') in gender_nums) + ')' if rest else '')

def form_label(k, d):
    rest = suffix.get(k)
    if not rest:
        return ''
    words, rest = ([], list(rest))
    word = WORD.get(d.get('form_note') or '')
    if word and d.get('form') in ('transformation', 'special'):
        words.append(word[0])
        if word[1] in rest:
            rest.remove(word[1])
    for t in list(rest):
        if t in REGION:
            words.append(REGION[t])
            rest.remove(t)
    tail = title(rest, d.get('num') in gender_nums) if rest else ''
    return ' '.join(words + ([tail] if tail else []))
dn = {k: display(k, d) for k, d in details.items()}
dup = collections.Counter(dn.values())
for k in details:
    if dup[dn[k]] > 1:
        dn[k] = display(k, details[k], full=True)
shared = sorted((v for v, c in collections.Counter(dn.values()).items() if c > 1))
if shared:
    warnings.append(str(len(shared)) + ' display names are shared by several records, e.g. ' + json.dumps(shared[:8]))
GEN = [(1, 151), (152, 251), (252, 386), (387, 493), (494, 649), (650, 721), (722, 809), (810, 905), (906, 1025)]
gen_of = lambda n: next((g for g, (a, b) in enumerate(GEN, 1) if a <= (n or 0) <= b), None)
main_of, members = ({}, {})
order_cls = {'Mega Evolution': 0, 'Primal Reversion': 1, 'Ultra Burst': 2, 'Terastal form': 3, 'Gigantamax': 4}
no_base = []
alias_of = {}
_sh = UP / 'include/constants/species.h'
if _sh.exists():
    _st = _sh.read_text(encoding='utf-8', errors='replace')
    for _m in re.finditer('^\\s*(SPECIES_\\w+)\\s*=\\s*(SPECIES_\\w+)\\s*,', _st, re.M):
        alias_of[_m.group(1)] = _m.group(2)
    for _m in re.finditer('^\\s*#\\s*define\\s+(SPECIES_\\w+)\\s+(SPECIES_\\w+)\\s*$', _st, re.M):
        alias_of.setdefault(_m.group(1), _m.group(2))

def resolve_alias(k, ks):
    seen = set()
    while k in alias_of and k not in seen and k not in ks:
        seen.add(k)
        k = alias_of[k]
    return k

def src_pos(x):
    s = details[x].get('src')
    return (s.get('file') or '', s.get('line_start') or 10 ** 9) if isinstance(s, dict) else ('', 10 ** 9)
for num, ks in groups.items():
    pre = os.path.commonprefix([kk[len('SPECIES_'):].split('_') for kk in ks]) if len(ks) > 1 else []
    base_key = 'SPECIES_' + '_'.join(pre) if pre else None
    if base_key in ks:
        main = base_key
    else:
        tgt = resolve_alias(base_key, ks) if base_key else None
        if tgt in ks and details[tgt]['form'] != 'transformation':
            main, how = tgt, 'alias'
        else:
            main, how = sorted(ks, key=lambda x: (details[x]['form'] == 'transformation', details[x]['form'] != 'regular', not details[x]['official'], src_pos(x), len(x), x))[0], 'order'
        if len(ks) > 1:
            no_base.append(details[main]['n'] + ' -> ' + main + ' (' + how + ')')
    others = sorted((x for x in ks if x != main), key=lambda x: (details[x]['form'] == 'transformation', details[x]['form'] == 'special', order_cls.get(details[x]['form_note'], 9), x))
    members[main] = [main] + others
    for x in others:
        main_of[x] = main
for k, d in details.items():
    if not d.get('num'):
        members[k] = [k]
ascii_up = lambda s: re.sub('[^A-Za-z0-9]+', ' ', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()).upper().split()
loc_file = rd(site / 'locations.json')
loc_by = {l['id']: l for l in loc_file['locations']}
METHOD_ORDER = ['Grass / cave', 'Surfing', 'Rock Smash', 'Old Rod', 'Good Rod', 'Super Rod', 'Fishing', 'Hidden']
TOD_ORDER = ['Morning', 'Day', 'Evening', 'Night']
pretty = lambda c: c.replace('_', ' ').title()
place_maps = collections.OrderedDict()
n_maps_all = 0
for p in sorted((site / 'locations').glob('*.json')):
    m = rd(p)
    n_maps_all += 1
    usable = [t for t in m['tables'] if t.get('read') and t.get('rows')]
    if not usable:
        continue
    l = loc_by.get(m['id'], {})
    region = (m.get('region') or {}).get('region') or l.get('region') or 'Other'
    name = m.get('n') or l.get('n') or pretty((m.get('sec') or 'MAPSEC_UNKNOWN').replace('MAPSEC_', ''))
    place_maps.setdefault((region, name), []).append((m, usable, l))
SUFFIX_TOK = {'HNS', 'SINNOH', 'FRLG'}

def label_of(map_id, name):
    toks = map_id[len('MAP_'):].split('_')
    while toks and toks[-1] in SUFFIX_TOK:
        toks.pop()
    nt = ascii_up(name)
    if toks[:len(nt)] == nt:
        toks = toks[len(nt):]
    out = []
    for t in toks:
        if re.fullmatch('B?\\d+F', t) or t.isdigit():
            out.append(t)
        else:
            out.append(re.sub('(?<=[A-Za-z])(?=\\d)', ' ', t.capitalize()))
    return ' '.join(out)

def table_sig(t):
    return json.dumps([t['method'], t.get('rod'), bool(t.get('post')), t.get('rate'), [[r['k'], r['min'], r['max'], r['pct'], len(r['slots'])] for r in t['rows']]], sort_keys=True)
tod_key = lambda x: (TOD_ORDER.index(x) if x in TOD_ORDER else 9, x)
meth_key = lambda x: (METHOD_ORDER.index(x) if x in METHOD_ORDER else 99, x)
used_slugs, places, map_index = (set(), [], {})
for (region, name), items in place_maps.items():
    slug = re.sub('[^a-z0-9]+', '-', (region + ' ' + name).lower()).strip('-')
    base_slug, i = (slug, 2)
    while slug in used_slugs:
        slug, i = (base_slug + '-' + str(i), i + 1)
    used_slugs.add(slug)
    multi = len(items) > 1
    areas = collections.OrderedDict()
    cats = collections.Counter()
    for m, usable, l in items:
        map_index[m['id']] = {'place': slug, 'sub': label_of(m['id'], name) if multi else ''}
        if l.get('cat'):
            cats[l['cat']] += 1
        merged = collections.OrderedDict()
        for t in usable:
            s = table_sig(t)
            e = merged.get(s)
            if e is None:
                merged[s] = {'method': t['method'], 'rod': t.get('rod'), 'tods': [t['tod']], 'post': bool(t.get('post')), 'rate': t.get('rate'), 'rows': [{'k': r['k'], 'min': r['min'], 'max': r['max'], 'pct': r['pct'], 'slots': len(r['slots'])} for r in t['rows']]}
            elif t['tod'] not in e['tods']:
                e['tods'].append(t['tod'])
        tabs = sorted(merged.values(), key=lambda t: (meth_key(t['method']), t['post'], t['rod'] or '', t['tods'][0] in ('Default',) and 1 or 0))
        for t in tabs:
            t['tods'].sort(key=tod_key)
        sig = json.dumps(tabs, sort_keys=True)
        a = areas.setdefault(sig, {'labels': [], 'tables': tabs})
        lab = map_index[m['id']]['sub']
        if lab and lab not in a['labels']:
            a['labels'].append(lab)
    area_list = [{'labels': a['labels'], 'tables': a['tables']} for a in areas.values()]
    seen = collections.OrderedDict()
    for a in area_list:
        for t in a['tables']:
            for r in t['rows']:
                s = seen.setdefault(r['k'], {'k': r['k'], 'm': [], 'post_only': True})
                if t['method'] not in s['m']:
                    s['m'].append(t['method'])
                if not t['post']:
                    s['post_only'] = False
    summary = sorted(seen.values(), key=lambda s: (details[s['k']]['num'] or 99999, s['k']) if s['k'] in details else (99999, s['k']))
    for s in summary:
        s['m'].sort(key=meth_key)
    cat = cats.most_common(1)[0][0] if cats else None
    wr(site / 'places' / (slug + '.json'), {'id': slug, 'n': name, 'region': region, 'cat': cat, 'summary': summary, 'areas': area_list})
    places.append({'id': slug, 'n': name, 'region': region, 'cat': cat, 'sp': len(summary), 'areas': len(area_list)})
order = [r for r in loc_file['regions'] if any((p['region'] == r for p in places))]
if any((p['region'] == 'Other' for p in places)):
    order.append('Other')
places.sort(key=lambda p: (order.index(p['region']), p['n']))
wr(site / 'places.json', {'regions': order, 'places': places})
wr(site / 'map_index.json', {k: v['place'] for k, v in map_index.items()})
hidden = set(main_of)
rows_by = {r['k']: r for r in index}

REGION_SYNONYMS = {'Alolan': 'Alola', 'Galarian': 'Galar', 'Hisuian': 'Hisui', 'Paldean': 'Paldea'}

def form_aliases(base_name, label, display_name, key):
    aliases = []
    def add(x):
        x = re.sub(r'\s+', ' ', str(x or '')).strip()
        if x and x.lower() not in {a.lower() for a in aliases}:
            aliases.append(x)
    add(display_name)
    add(re.sub(r'[()]', ' ', display_name))
    if label and label != 'Regular':
        add(label + ' ' + base_name)
        add(base_name + ' ' + label)
        add(base_name + ' (' + label + ' Form)')
        add(label + ' form ' + base_name)
        syn = REGION_SYNONYMS.get(label)
        if syn:
            add(syn + ' ' + base_name)
            add(base_name + ' ' + syn)
            add(syn + ' form ' + base_name)
    add(key.replace('SPECIES_', '').replace('_', ' ').title())
    return aliases

def form_meta(x, base_key, include_evo=False):
    d = details[x]
    row = rows_by.get(x, {})
    label = form_label(x, d) or ('Regular' if x == base_key else 'Alternate form')
    meta = {
        'k': x,
        'label': label,
        'dn': dn[x],
        'note': d.get('form_note'),
        'form': d.get('form'),
        't': d.get('t') or [],
        'bst': d.get('bst') or 0,
        'ab': row.get('ab') or [a['k'] for a in d.get('abilities', []) if not a.get('hidden')],
        'ha': row.get('ha') or [a['k'] for a in d.get('abilities', []) if a.get('hidden')],
        'r': row.get('r') or sorted({e.get('region') for e in d.get('enc', []) if e.get('region')}),
        'a': row.get('a') or d.get('acq') or [],
        'e': row.get('e') if row.get('e') is not None else len(d.get('enc', [])),
        'places': len({e.get('grp') or e.get('place') for e in d.get('enc', []) if e.get('grp') or e.get('place')}),
        'aliases': form_aliases(details[base_key]['n'], label, dn[x], x),
    }
    if include_evo:
        meta['evo_from'] = d.get('evo_from') or []
        meta['evo_to'] = d.get('evo_to') or []
    return meta

listing, all_forms, dup_labels = ([], collections.Counter(), [])
for r in index:
    k = r['k']
    d = details[k]
    d['dn'] = dn[k]
    d['g'] = gen_of(d.get('num'))
    if k in main_of:
        d['base'] = main_of[k]
    if k in members:
        d['forms'] = [form_meta(x, k, include_evo=True) for x in members[k]]
        lbls = [f['label'] for f in d['forms']]
        if len(set(lbls)) != len(lbls):
            dup_labels.append(k)
    for lst in (d['enc'], d['enc_unread']):
        for e in lst:
            mi = map_index.get(e['map'])
            e['grp'] = mi['place'] if mi else None
            e['sub'] = mi['sub'] if mi else ''
    all_forms[d['form']] += 1
    wr(site / 'species' / (k + '.json'), d)
    if k in hidden:
        continue
    fx = [details[x] for x in members[k]]
    r['dn'], r['g'], r['f'] = (d['n'], d['g'], d['form'])
    r['xt'] = sorted({t for f in fx for t in f['t']} - set(r['t']))
    r['fm'] = [dn[x] for x in members[k] if x != k]
    r['forms'] = [form_meta(x, k) for x in members[k]]
    listing.append(r)
listing.sort(key=lambda r: (r['num'] or 99999, r['k']))
wr(site / 'species_index.json', listing)
wr(site / 'form_index.json', {k: {'base': b, 'label': next((f['label'] for f in details[b]['forms'] if f['k'] == k)), 'dn': dn[k]} for k, b in main_of.items()})
wr(site / 'names.json', {k: dn[k] for k in details})
n_off = sum((1 for r in listing if r.get('o')))
info['counts'].update({'records': len(index), 'species': len(listing), 'official_species': n_off, 'grouped_forms': len(hidden), 'places': len(places), 'places_by_region': dict(collections.Counter((p['region'] for p in places))), 'forms': dict(all_forms), 'maps_in_database': len(loc_file['locations'])})
info['generations'] = {str(g): c for g, c in sorted(collections.Counter((r['g'] for r in listing if r['g'])).items())}
wr(site / 'index.json', info)
L = ['', '## Player-facing data', '- Records in the database: ' + str(len(index)) + '; Pokedex entries listed: ' + str(len(listing)) + '; alternate forms grouped under their National Dex entry: ' + str(len(hidden)), '- Forms reclassified from macro arguments: ' + str(len(reclassified)) + ' ' + json.dumps(reclassified[:8]), '- Entries per generation: ' + json.dumps(info['generations']), '- Examples: ' + json.dumps({k: dn[k] for k in ['SPECIES_CHARIZARD_MEGA_X', 'SPECIES_CHARIZARD_MEGA_Y', 'SPECIES_CHARIZARD_GMAX', 'SPECIES_RATTATA_ALOLA', 'SPECIES_MEOWTH_GALAR', 'SPECIES_GROWLITHE_HISUI', 'SPECIES_GROUDON_PRIMAL'] if k in dn}), '- Charizard forms: ' + json.dumps([f['label'] for f in details['SPECIES_CHARIZARD']['forms']]) if 'SPECIES_CHARIZARD' in details else '- Charizard not present', '- Largest groups: ' + json.dumps(sorted(((len(v), details[k]['n']) for k, v in members.items()), reverse=True)[:6]), '- Entries with duplicate form labels: ' + str(len(dup_labels)) + ' ' + json.dumps(dup_labels[:6]), '- Maps with files: ' + str(n_maps_all) + ' of ' + str(len(loc_file['locations'])) + ' maps in the database (all kept); maps with usable wild tables: ' + str(len(map_index)), '- Places with wild Pokemon: ' + str(len(places)) + ' ' + json.dumps(info['counts']['places_by_region'])]
L.append('- Main form chosen where no plain-species record exists (%d; alias = game default-form alias, order = species file order): %s' % (len(no_base), json.dumps(no_base)))
L += ['- Warning: ' + w for w in warnings[:20]]
rep = root / 'SITE_DATA_REPORT.md'
rep.write_text((rep.read_text(encoding='utf-8') if rep.exists() else '') + '\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
