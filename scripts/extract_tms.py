import collections, json, pathlib, re, sys
root = pathlib.Path(__file__).resolve().parent.parent
UP = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / '.upstream'
site = root / 'public' / 'data' / 'site'
rd = lambda p: json.loads(p.read_text(encoding='utf-8'))
txt = lambda p: p.read_text(encoding='utf-8', errors='replace') if p.exists() else ''
strip_c = lambda s: re.sub('/\\*.*?\\*/|//[^\\n]*', '', s, flags=re.S)
problems = []
hdr = strip_c(txt(UP / 'include/constants/tms_hms.h'))

def foreach(name):
    m = re.search('#define\\s+%s\\(F\\)(.*?)(?:\\n\\s*\\n|\\n#define|\\n#endif)' % name, hdr, re.S)
    return re.findall('F\\((\\w+)\\)', m.group(1)) if m else []
tms, hms = (foreach('FOREACH_TM'), foreach('FOREACH_HM'))
mach, machines = ({}, collections.OrderedDict())
for kind, names in (('TM', tms), ('HM', hms)):
    for i, n in enumerate(names, 1):
        mid = '%s%02d' % (kind, i)
        machines[mid] = {'id': mid, 'kind': kind, 'num': i, 'move': 'MOVE_' + n, 'item': 'ITEM_%s_%s' % (kind, n)}
        for tok in ('ITEM_%s_%s' % (kind, n), 'ITEM_%s%02d' % (kind, i), 'ITEM_%s%d' % (kind, i)):
            mach[tok] = mid
items_h = txt(UP / 'include/constants/items.h')
missing_alias = [m for m in machines if not re.search('\\bITEM_%s\\b' % m, items_h)]
items_src = strip_c(txt(UP / 'src/data/items.h'))
price = {}
for m in re.finditer('\\[(ITEM_\\w+)\\]\\s*=\\s*\\{', items_src):
    seg = items_src[m.end():m.end() + 1500]
    cut = seg.find('[ITEM_')
    p = re.search('\\.price\\s*=\\s*(\\d+)', seg[:cut] if cut >= 0 else seg)
    if p:
        price[m.group(1)] = int(p.group(1))
for mid, mm in machines.items():
    mm['price'] = next((price[t] for t in (mm['item'], 'ITEM_%s%02d' % (mm['kind'], mm['num'])) if t in price), None)
defs = {'TRUE': '1', 'FALSE': '0', 'TESTING': '0'}
mk = txt(UP / 'Makefile')
for m in re.finditer('-D(\\w+)(?:=(\\w+))?', mk):
    defs.setdefault(m.group(1), m.group(2) or '1')
for m in re.finditer('^(\\w+)\\s*\\??=\\s*(\\d+)\\s*$', mk, re.M):
    defs.setdefault(m.group(1), m.group(2))
for p in sorted((UP / 'include/config').glob('*.h')) + sorted((UP / 'include/constants').glob('*.h')) + sorted((UP / 'include/gba').glob('*.h')):
    for line in strip_c(txt(p)).splitlines():
        m = re.match('\\s*#\\s*define\\s+([A-Za-z_]\\w*)\\s+(\\S.*?)\\s*$', line)
        if m and m.group(1) not in defs:
            defs[m.group(1)] = m.group(2)

def ev(expr, depth=0):
    if depth > 14:
        raise ValueError(expr)
    e = expr.strip()
    if '?' in e:
        c, rest = e.split('?', 1)
        a, b = rest.rsplit(':', 1)
        return ev(a, depth + 1) if ev(c, depth + 1) else ev(b, depth + 1)
    e = re.sub('defined\\s*\\(?\\s*(\\w+)\\s*\\)?', lambda m: '1' if m.group(1) in defs else '0', e)
    e = e.replace('&&', ' and ').replace('||', ' or ')
    e = re.sub('!(?!=)', ' not ', e)

    def sub(m):
        t = m.group(0)
        if t in ('and', 'or', 'not'):
            return t
        if t in defs:
            return '(%d)' % ev(defs[t], depth + 1)
        raise ValueError(t)
    e = re.sub('(?<![\\w])[A-Za-z_]\\w*', sub, e)
    return int(eval(e, {'__builtins__': {}}, {}))
unresolved_cond = []

def safe(rest):
    try:
        return bool(ev(rest))
    except Exception:
        unresolved_cond.append(rest.strip()[:60])
        return False

def preprocess(src):
    out, stack, active = ([], [], True)
    for line in src.splitlines():
        m = re.match('\\s*#\\s*(if|ifdef|ifndef|elif|else|endif)\\b(.*)', line)
        if not m:
            if active:
                out.append(line)
            continue
        d, rest = m.groups()
        if d in ('if', 'ifdef', 'ifndef'):
            c = safe(rest) if d == 'if' else (rest.strip() in defs) == (d == 'ifdef')
            stack.append([active, c, active and c])
            active = stack[-1][2]
        elif d == 'elif' and stack:
            s = stack[-1]
            c = not s[1] and safe(rest)
            s[1], s[2] = (s[1] or c, s[0] and c)
            active = s[2]
        elif d == 'else' and stack:
            s = stack[-1]
            s[2] = s[0] and (not s[1])
            s[1] = True
            active = s[2]
        elif d == 'endif' and stack:
            active = stack.pop()[0]
    return '\n'.join(out)
pp = {}
mv_files = [UP / 'src/data/moves_info.h'] + sorted((UP / 'src/data').glob('**/moves_info*.h'))
mv_src = preprocess(strip_c(''.join((txt(p) for p in dict.fromkeys(mv_files)))))
for m in re.finditer('\\[(MOVE_\\w+)\\]\\s*=\\s*\\{', mv_src):
    seg = mv_src[m.end():m.end() + 2500]
    cut = seg.find('[MOVE_')
    p = re.search('\\.pp\\s*=\\s*([^,\\n}]+)', seg[:cut] if cut >= 0 else seg)
    if p:
        try:
            pp[m.group(1)] = ev(p.group(1))
        except Exception:
            unresolved_cond.append(m.group(1) + ' pp ' + p.group(1)[:40])
moves = rd(site / 'moves.json')
for mm in machines.values():
    mm['pp'] = pp.get(mm['move'])
    if mm['move'] not in moves:
        problems.append(mm['id'] + ' move is not in the move list: ' + mm['move'])
flag_def = {}
for p in sorted((UP / 'include/constants').glob('flags*.h')):
    for m in re.finditer('#define\\s+(FLAG_\\w+)\\s+(\\w+)', strip_c(txt(p))):
        flag_def[m.group(1)] = m.group(2)

def flag_root(f):
    seen = set()
    while f in flag_def and f not in seen:
        seen.add(f)
        f = flag_def[f]
    return f
OFF = {'FLAG_SYS_POKEMON_GET'}
off_flag = lambda f: bool(f) and flag_root(f) in OFF
maps = {}
for d in sorted((UP / 'data/maps').iterdir()):
    if (d / 'map.json').exists():
        maps[d.name] = json.loads(txt(d / 'map.json'))
listed = set()
mg = UP / 'data/maps/map_groups.json'
if mg.exists():
    for k, v in json.loads(txt(mg)).items():
        if k != 'group_order' and isinstance(v, list):
            listed.update(v)
if not listed:
    listed = set(maps)
    problems.append('map_groups.json not read; all maps assumed in the game')
inc_re = re.compile('\\.include\\s+"([^"]+)"')
included, todo = (set(), ['data/event_scripts.s'])
while todo:
    f = todo.pop()
    for i in inc_re.findall(txt(UP / f)):
        if i not in included:
            included.add(i)
            todo.append(i)
if not included:
    problems.append('event_scripts.s includes not read; all script files assumed in the game')
labels, skipped_files = ({}, [])
lab_re = re.compile('^([A-Za-z_]\\w*):{1,2}(?:\\s|$)')
files = [(p, d.name) for d in sorted((UP / 'data/maps').iterdir()) for p in [d / 'scripts.inc'] if p.exists() and d.name in listed]
files += [(p, None) for p in sorted((UP / 'data/scripts').glob('**/*.inc'))]
for p, mapdir in files:
    rel = str(p.relative_to(UP)).replace('\\', '/')
    if included and rel not in included:
        skipped_files.append(rel)
        continue
    cur = None
    for line in txt(p).splitlines():
        m = lab_re.match(line)
        if m:
            cur = m.group(1)
            labels[cur] = {'file': rel, 'map': mapdir, 'body': []}
        elif cur:
            labels[cur]['body'].append(line.split('@')[0])
setc = {}
for p, _ in files:
    for line in txt(p).splitlines():
        m = re.match('\\s*\\.set\\s+(\\w+)\\s*,\\s*(\\w+)', line)
        if m:
            setc[m.group(1)] = m.group(2)

def rv(x, d=0):
    if re.fullmatch('\\d+', x or ''):
        return int(x)
    return rv(setc[x], d + 1) if x in setc and d < 8 else None
tok = re.compile('[A-Za-z_]\\w*')
parents = collections.defaultdict(set)
for n, l in labels.items():
    l['text'] = '\n'.join(l['body'])
    for t in set(tok.findall(l['text'])):
        if t in labels and t != n:
            parents[t].add(n)
roots = collections.defaultdict(set)
dis_events = 0
for dn, mj in maps.items():
    if dn not in listed:
        continue
    if dn + '_MapScripts' in labels:
        roots[dn + '_MapScripts'].add(dn)
    for key in ('object_events', 'coord_events', 'bg_events'):
        for e in mj.get(key, []):
            s = e.get('script')
            if s in labels:
                if off_flag(e.get('flag')):
                    dis_events += 1
                else:
                    roots[s].add(dn)
c_refs = set()
for p in sorted((UP / 'src').glob('**/*.c')):
    c_refs.update((t for t in set(tok.findall(txt(p))) if t in labels))
reach, queue = (set(), list(roots) + list(c_refs))
while queue:
    n = queue.pop()
    if n in reach:
        continue
    reach.add(n)
    queue.extend((t for t in set(tok.findall(labels[n]['text'])) if t in labels))
memo = {}

def origin(n, stack=()):
    if n in memo:
        return memo[n]
    if labels[n]['map']:
        r = {labels[n]['map']}
    else:
        r = set(roots.get(n, ()))
        for p in parents.get(n, ()):
            if p in reach and p not in stack:
                r |= origin(p, stack + (n,))
    memo[n] = r
    return r
locs = {l['id']: l for l in rd(site / 'locations.json')['locations']}
map_place = rd(site / 'map_index.json')
places = {p['id']: p for p in rd(site / 'places.json')['places']}

def clean_place_text(x):
    x = re.sub(r'\bSs\b', 'S.S.', x or '')
    x = re.sub(r"\b(Steven)s\s+(Room)\b", r"\1's \2", x)
    return x

def where(mid):
    l = locs.get(mid, {})
    slug = map_place.get(mid)
    pl = places.get(slug) if slug else None
    region = l.get('region') or (pl or {}).get('region')
    if not region:
        region = 'Sinnoh' if mid.endswith('_SINNOH') else 'Johto' if mid.endswith('_HNS') else None
    base = (pl or {}).get('n') or l.get('n')
    toks = [t for t in mid[4:].split('_') if t not in ('HNS', 'SINNOH', 'FRLG')]
    floors = [t for t in toks if re.fullmatch('B?\\d+F', t)]
    words = [t for t in toks if t not in floors]
    bkey = re.sub('[^A-Za-z0-9]+', '', base or '').upper()
    acc, k_ = ('', 0)
    while base and k_ < len(words) and (len(acc) < len(bkey)):
        acc += words[k_]
        k_ += 1
    rest = words[k_:] if base and acc == bkey else words if not base else []
    fixed = []
    for i, w in enumerate(rest):
        w = 'S.S.' if w == 'SS' else w.capitalize()
        w = re.sub('^([A-Za-z]+?)(\\d+)$', '\\1 \\2', w)
        if i + 1 < len(rest) and rest[i + 1] in ('HOUSE', 'HOME', 'ROOM', 'OFFICE') and (len(w) > 3) and w.endswith('s'):
            w = w[:-1] + "'s"
        fixed.append(w)
    rest_txt = ' '.join(fixed)
    if rest_txt == 'Room' and floors:
        rest_txt = ''
    place_words = {'Department', 'Game', 'Gym', 'Pokemon', 'Contest', 'Mart', 'Lab', 'Laboratory', 'Institute', 'Hideout', 'Museum', 'Lighthouse', 'School', 'Hall', 'Center'}
    if not base:
        name, sub = (rest_txt, ' '.join(floors))
    elif pl or not rest:
        name, sub = (base, ' '.join(([rest_txt] if rest_txt else []) + floors))
    elif any((w.capitalize() in place_words for w in rest)):
        name, sub = (rest_txt if re.match('Route\\s*\\d+', base) else re.sub('\\s+(City|Town)$', '', base) + ' ' + rest_txt, ' '.join(floors))
    else:
        name, sub = (base, ' '.join([rest_txt] + floors))
    return {'region': region or 'Other', 'place': clean_place_text(name.strip()), 'sub': clean_place_text(sub.strip()), 'link': slug}
map_id = {dn: mj.get('id') for dn, mj in maps.items()}
recs, unclassified, unreachable, ambiguous = ([], [], [], [])
for dn, mj in maps.items():
    if dn not in listed:
        continue
    for e in mj.get('object_events', []):
        it = e.get('trainer_sight_or_berry_tree_id')
        if it in mach and 'FindItem' in str(e.get('script')):
            if off_flag(e.get('flag')):
                dis_events += 1
            else:
                recs.append((mach[it], map_id[dn], 'pickup', None, None, '', ''))
    for e in mj.get('bg_events', []):
        if e.get('type') == 'hidden_item' and e.get('item') in mach:
            if off_flag(e.get('flag')):
                dis_events += 1
            else:
                recs.append((mach[e['item']], map_id[dn], 'hidden', None, None, '', ''))
GENERIC = {'BOY', 'GIRL', 'MAN', 'WOMAN', 'NURSE', 'FISHERMAN', 'BEAUTY', 'GENTLEMAN', 'HIKER', 'CAMPER', 'PICNICKER', 'SAILOR', 'SCIENTIST', 'CLERK', 'WORKER', 'POKEFAN', 'EXPERT', 'MANIAC', 'PSYCHIC', 'LASS', 'YOUNGSTER', 'OLD', 'KIMONO', 'BLACKBELT', 'RICH', 'TUBER', 'SWIMMER', 'COOLTRAINER', 'NINJA', 'TWIN', 'BIRDKEEPER', 'COLLECTOR', 'GAMER', 'SCHOOL', 'ARTIST', 'TEACHER', 'ROCKET', 'AQUA', 'MAGMA', 'GRUNT', 'MART', 'BIKER', 'BUG', 'CHEF', 'COOK', 'DOCTOR', 'DAYCARE', 'SHOPKEEPER', 'POLICE', 'GUITARIST', 'FAT', 'LITTLE', 'LEADER', 'ITEM', 'BALL', 'NPC'}

def npc_for(n, dn):
    seen, q = ({n}, [n])
    while q:
        x = q.pop()
        for e in maps[dn].get('object_events', []):
            if e.get('script') == x:
                m = re.fullmatch('OBJ_EVENT_GFX_([A-Z]+)', e.get('graphics_id') or '')
                return m.group(1).capitalize() if m and m.group(1) not in GENERIC else ''
        for p in parents.get(x, ()):
            if p not in seen:
                seen.add(p)
                q.append(p)
    return ''
cond = collections.defaultdict(set)
ignored = 0
for n, l in labels.items():
    hits = [t for t in set(tok.findall(l['text'])) if t in mach]
    if not hits:
        continue
    if n not in reach:
        unreachable.extend(((mach[t], n, l['file'], next((ln.strip()[:70] for ln in l['text'].splitlines() if t in ln), '')) for t in hits))
        continue
    org = origin(n)
    if not org or len(org) > 3:
        ambiguous.append((n, l['file'], sorted(org)[:4]))
        continue
    body = l['text']
    anc = [body] + [labels[p]['text'] for p in parents.get(n, ()) if p in reach]
    badge = any((re.search('setflag\\s+FLAG_BADGE\\d+_GET', a) for a in anc))
    sub_text, seen_l, front = ([body], {n}, [n])
    for _ in range(4):
        nxt = []
        for x in front:
            for t2 in set(tok.findall(labels[x]['text'])):
                if t2 in labels and t2 not in seen_l:
                    seen_l.add(t2)
                    nxt.append(t2)
                    sub_text.append(labels[t2]['text'])
        front = nxt
    below = '\n'.join(sub_text)
    for t in hits:
        lines_t = [ln for ln in body.splitlines() if re.search('\\b%s\\b' % t, ln)]
        if all((re.match('\\s*(?:checkitem\\w*|bufferitemname)\\b', ln) for ln in lines_t)):
            ignored += 1
            continue
        kind, note, coins, pr = (None, '', None, None)
        verb = '(?:giveitem\\w*|additem|finditem)\\s+(?:\\w+\\s*,\\s*)?%s\\b' % t
        trade = re.search('setvar\\s+VAR_\\w+\\s*,\\s*(ITEM_(?!TM|HM)\\w+)', body)
        if re.search(verb, body):
            rc = re.search('removecoins\\s+(\\w+)', body)
            rm = re.search('removemoney\\s+(\\w+)', body)
            if rc and rv(rc.group(1)) is not None:
                kind, coins = ('coins', rv(rc.group(1)))
            elif rm and rv(rm.group(1)) is not None:
                kind, pr = ('shop', rv(rm.group(1)))
            elif re.search('finditem\\s+%s\\b' % t, body):
                kind = 'pickup'
            else:
                kind, note = ('gift', 'Gym Leader reward' if badge else '')
        elif re.search('\\.2byte\\s+%s\\b' % t, body):
            kind, pr = ('shop', machines[mach[t]]['price'])
        elif re.search('setvar\\s+VAR_TEMP_1\\s*,\\s*%s\\b' % t, body) and re.search('setvar\\s+VAR_TEMP_2\\s*,\\s*\\w+', body):
            c = rv(re.search('setvar\\s+VAR_TEMP_2\\s*,\\s*(\\w+)', body).group(1))
            if c is not None:
                kind, coins = ('coins', c)
        else:
            mv = re.search('setvar\\s+(VAR_\\w+)\\s*,\\s*%s\\b' % t, body)
            if mv and re.search('(?:additem|giveitem\\w*)\\s+(?:\\w+\\s*,\\s*)?%s\\b' % mv.group(1), below):
                kind = 'gift'
                if trade:
                    note = 'Trade a ' + ' '.join((w.capitalize() for w in trade.group(1)[5:].split('_')))
            elif re.match('\\s*(?:bufferitemname|setvar)\\b', lines_t[0] if lines_t else '') and re.search('bufferitemname\\s+\\w+\\s*,\\s*%s\\b' % t, body):
                ignored += 1
                continue
        if not kind:
            unclassified.append((mach[t], n, l['file'], (lines_t[0].strip() if lines_t else '')[:70]))
            continue
        pr = pr if kind == 'shop' else None
        groups_ = [(org, note)]
        pl_ = [p for p in parents.get(n, ()) if p in reach]
        guarded = [p for p in pl_ if re.search('checkitem\\s+%s\\b' % t, labels[p]['text'])]
        sets_flag = bool(re.search('setflag\\s+FLAG_\\w*(?:RECEIVED|GOT)\\w*', below))
        if kind == 'gift' and guarded:
            plain = [p for p in pl_ if p not in guarded]
            if labels[n]['map']:
                cross = set().union(*(origin(p) for p in guarded)) - org
                own = not sets_flag and (not plain)
                groups_ = [(set() if own else org, note), (cross | (org if own else set()), 'Recovery')]
            else:
                groups_ = [(set().union(*(origin(p) for p in plain)) if plain else set(), note), (set().union(*(origin(p) for p in guarded)), 'Recovery')]
        for gm, gnote in groups_:
            for dn in gm:
                recs.append((mach[t], map_id.get(dn), kind, pr, coins, gnote, npc_for(n, dn) if kind == 'gift' else ''))
                for a in anc:
                    for f in re.findall('(?:goto_if_(?:un)?set|call_if_(?:un)?set)\\s+(FLAG_\\w+)', a):
                        cond[mach[t], n].add(f)
dup = 0
out = {mid: collections.OrderedDict() for mid in machines}
unresolved_map = []
for mid, mp, kind, pr, coins, note, flag in recs:
    if not mp:
        unresolved_map.append(mid)
        continue
    w = where(mp)
    key = (w['region'], w['place'], w['sub'], kind, pr, coins, note)
    if key in out[mid]:
        dup += 1
        continue
    out[mid][key] = {'region': w['region'], 'place': w['place'], 'sub': w['sub'], 'link': w['link'], 'how': kind, 'price': pr, 'coins': coins, 'note': note, 'npc': flag or ''}
for mid in out:
    rich = {(v['region'], v['place'], v['sub']): v for v in out[mid].values() if v['how'] == 'gift' and v['note'] == 'Gym Leader reward'}
    for key in [k for k, v in out[mid].items() if v['how'] == 'gift' and (not v['note']) and ((v['region'], v['place'], v['sub']) in rich)]:
        v = out[mid][key]
        keep = rich[v['region'], v['place'], v['sub']]
        keep['npc'] = keep['npc'] or v['npc']
        del out[mid][key]
        dup += 1
for mid in out:
    if any((v['note'] == 'Recovery' for v in out[mid].values())):
        for v in out[mid].values():
            if v['how'] == 'gift' and (not v['note']):
                v['note'] = 'Original gift'
ROWS = []
for mid, mm in machines.items():
    by = collections.OrderedDict()
    for v in out[mid].values():
        by.setdefault(v['region'], []).append({k: v[k] for k in ('place', 'sub', 'link', 'how', 'price', 'coins', 'note', 'npc')})
    regs = sorted(by, key=lambda r: ['Hoenn', 'Kanto', 'Sevii Islands', 'Johto', 'Sinnoh', 'Other'].index(r) if r in ['Hoenn', 'Kanto', 'Sevii Islands', 'Johto', 'Sinnoh', 'Other'] else 9)
    ROWS.append({'id': mid, 'kind': mm['kind'], 'num': mm['num'], 'move': mm['move'], 'pp': mm['pp'], 'regions': [{'region': r, 'entries': by[r]} for r in regs]})
(site / 'tms.json').write_text(json.dumps(ROWS, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
cnt = lambda lst: len(lst)
no_loc = [r['id'] for r in ROWS if not r['regions']]
hows = collections.Counter((v['how'] for mid in out for v in out[mid].values()))
L = ['', '## TMs and HMs', '- TMs found: %d, HMs found: %d' % (len(tms), len(hms)), '- Numeric item names missing from items.h: %s' % (missing_alias[:6] or 'none'), '- Acquisition records: %s; duplicates removed: %d; disabled events skipped: %d' % (dict(hows), dup, dis_events), '- Machines without any acquisition record (%d): %s' % (len(no_loc), no_loc), '- Records without a map: %d; script files not included by the game: %d; labels reachable only from C code: %d' % (len(unresolved_map), len(skipped_files), len(c_refs)), '- Prices missing for machines: %d; PP missing: %d' % (sum((1 for m in machines.values() if m['price'] is None)), sum((1 for m in machines.values() if m['pp'] is None))), '- Unreachable TM/HM scripts (%d): %s' % (len(unreachable), json.dumps(unreachable[:60])), '- Unclassified TM/HM mentions (%d): %s' % (len(unclassified), json.dumps(unclassified[:60])), '- Scripts with unclear location (%d): %s' % (len(ambiguous), json.dumps(ambiguous[:15]))]
for mid in ['TM13', 'TM26', 'TM35', 'TM51', 'TM54', 'TM70', 'TM76', 'TM93'] + [m for m in machines if m.startswith('HM')]:
    if mid in machines:
        r = next((x for x in ROWS if x['id'] == mid))
        L.append('- %s %s PP %s price %s: %s' % (mid, machines[mid]['move'], machines[mid]['pp'], machines[mid]['price'], json.dumps([(g['region'], [(e['place'], e['sub'], e['how'], e['price'], e['coins'], e['note']) for e in g['entries']]) for g in r['regions']])))
L += ['- Problem: ' + p for p in problems]
L.append('- Menu or check mentions ignored: %d; unresolved conditions: %s' % (ignored, json.dumps(unresolved_cond[:10])))
(root / 'TM_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
