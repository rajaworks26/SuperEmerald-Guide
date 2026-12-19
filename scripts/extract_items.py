import collections, json, re, sys
import extract_tms as T
root, UP, site = T.root, T.UP, T.site
txt, strip_c, ev, pre, tok, labels, parents, reach, maps, rd = T.txt, T.strip_c, T.ev, T.preprocess, T.tok, T.labels, T.parents, T.reach, T.maps, T.rd
STR = '"((?:[^"\\\\]|\\\\.)*)"'
pretty = lambda s, p='': s[len(p):].replace('_', ' ').title() if s.startswith(p) else s.replace('_', ' ').title()
unresolved = []

def evp(x):
    x = x.strip()
    while x.startswith('(') and x.endswith(')') and x[1:-1].count('(') == x[1:-1].count(')'):
        x = x[1:-1].strip()
    return ev(x)

def block(s, i):
    d = 0
    for j in range(i, len(s)):
        d += (s[j] == '{') - (s[j] == '}')
        if d == 0:
            return s[i:j + 1]
    return s[i:]
lit = lambda s: re.sub('\\s+', ' ', ''.join(re.findall(STR, s)).replace('\\n', ' ').replace('\\p', ' ').replace('\\l', ' ')).strip()

ih = pre(strip_c(txt(UP / 'include/constants/items.h')))
alias = {}
for m in re.finditer('#define\\s+(ITEM_\\w+)\\s+(ITEM_\\w+)\\s*$', ih, re.M):
    alias[m.group(1)] = m.group(2)
for m in re.finditer('^\\s*(ITEM_\\w+)\\s*=\\s*(ITEM_\\w+)\\s*,', ih, re.M):
    alias[m.group(1)] = m.group(2)

def canon(i):
    for _ in range(10):
        if i in alias:
            i = alias[i]
    return i
src = pre(strip_c(txt(UP / 'src/data/items.h')))
strs = {m.group(1): lit(m.group(2)) for m in re.finditer('(\\w+)\\[\\]\\s*=\\s*(?:_|COMPOUND_STRING)\\(((?:\\s*"(?:[^"\\\\]|\\\\.)*"\\s*)+)\\)', src)}
sell_div = None
cfg = T.defs.get('I_SELL_VALUE_FRACTION')
if cfg is not None:
    try:
        sell_div = evp(cfg)
    except Exception:
        sell_div = None
defn, dup_defs = (collections.OrderedDict(), 0)
for m in re.finditer('\\[(ITEM_\\w+)\\]\\s*=\\s*\\{', src):
    k = canon(m.group(1))
    b = block(src, m.end() - 1)
    d = {'f': {}}
    for f in re.finditer('\\.(\\w+)\\s*=\\s*([A-Za-z_]\\w*|\\d+)\\s*,', b):
        d['f'].setdefault(f.group(1), f.group(2))
    nm = re.search('\\.name\\s*=\\s*\\w+\\(\\s*' + STR, b)
    d['n'] = lit(nm.group(0).split('(', 1)[1]) if nm else ''
    ds = re.search('\\.description\\s*=\\s*(?:COMPOUND_STRING|_)\\(((?:\\s*"(?:[^"\\\\]|\\\\.)*"\\s*)+)\\)', b)
    d['d'] = lit(ds.group(1)) if ds else strs.get((re.search('\\.description\\s*=\\s*(\\w+)', b) or [0, ''])[1], '')
    pm = re.search('\\.price\\s*=\\s*([^,\\n]+),', b)
    d['price'] = None
    if pm:
        try:
            d['price'] = evp(pm.group(1))
        except Exception:
            unresolved.append((k, pm.group(1).strip()[:50]))
    if k in defn:
        dup_defs += 1
        continue
    defn[k] = d
isma = lambda k: bool(re.match('ITEM_(TM|HM)(_|\\d)', k))
placeholder = lambda k, d: k in ('ITEM_NONE',) or k.endswith('LIST_END') or not d['n'] or bool(re.fullmatch('[?\\-\\s]*', d['n'])) or 'UNUSED' in k
machines_n = sum((isma(k) for k in defn))
excluded = [k for k, d in defn.items() if not isma(k) and placeholder(k, d)]
universe = {k for k, d in defn.items() if not isma(k) and k not in excluded}

evo_use = collections.defaultdict(list)
names = rd(site / 'names.json')
pk = T.root / 'public' / 'data' / 'pokemon.json'
for u in (rd(pk)['species'] if pk.exists() else []):
    for e in u.get('evolutions') or []:
        p = str(e.get('param') or '')
        if p.startswith('ITEM_') and canon(p) in universe:
            evo_use[canon(p)].append({'from': u['id'], 'to': canon_sp if (canon_sp := e.get('target')) else None, 'method': (e.get('method') or '').replace('EVO_', '').replace('_', ' ').title()})
spec = collections.OrderedDict()
for p in sorted((UP / 'src/data/pokemon/species_info').glob('**/*.h')):
    s = pre(strip_c(txt(p)))
    ms = list(re.finditer('\\[(SPECIES_\\w+)\\]\\s*=\\s*\\{', s))
    for i, m in enumerate(ms):
        b = s[m.end():ms[i + 1].start() if i + 1 < len(ms) else len(s)]
        g = lambda f: (re.search('\\.%s\\s*=\\s*(\\w+)' % f, b) or [0, None])[1]
        spec[m.group(1)] = (g('itemCommon'), g('itemRare'), g('formChangeTable'))
fc = pre(strip_c(txt(UP / 'src/data/pokemon/form_change_tables.h')))
tabs = {m.group(1): m.group(2) for m in re.finditer('(\\w+)\\[\\]\\s*=\\s*\\{(.*?)\\n\\};', fc, re.S)}
mega, other_form = ([], collections.Counter())
for sp, (c, r, ft) in spec.items():
    for e in re.finditer('\\{\\s*(FORM_CHANGE_\\w+)\\s*,\\s*(SPECIES_\\w+)\\s*(?:,\\s*([^}]*))?\\}', tabs.get(ft, '')):
        it = re.search('ITEM_\\w+', e.group(3) or '')
        if it and 'MEGA' in e.group(1):
            mega.append({'base': sp, 'form': e.group(2), 'item': canon(it.group(0))})
        elif it:
            other_form[e.group(1)] += 1
pc = txt(UP / 'src/pokemon.c')
fn = {}
for name in ('SetWildMonHeldItem', 'CanFirstMonBoostHeldItemRarity'):
    m = re.search('\\b%s\\s*\\([^)]*\\)\\s*\\{' % name, pc)
    fn[name] = block(pc, m.end() - 1) if m else ''
RATES = {'common': 50, 'rare': 5, 'boosted_common': 60, 'boosted_rare': 20, 'identical': 100, 'basis': 'figures supplied in the request; the numeric literals in the source are listed below for comparison'}

def wild(k):
    p = site / 'species' / (k + '.json')
    return p.exists() and bool(rd(p).get('enc'))
held = collections.defaultdict(list)
for sp, (c, r, ft) in spec.items():
    c, r = (canon(c) if c else None, canon(r) if r else None)
    w = wild(sp)
    if c and c in universe and c == r:
        held[c].append({'k': sp, 'slot': 'both', 'pct': 100, 'boosted': 100, 'wild': w})
        continue
    if c in universe:
        held[c].append({'k': sp, 'slot': 'common', 'pct': RATES['common'], 'boosted': RATES['boosted_common'], 'wild': w})
    if r in universe:
        held[r].append({'k': sp, 'slot': 'rare', 'pct': RATES['rare'], 'boosted': RATES['boosted_rare'], 'wild': w})
acq = collections.defaultdict(list)
nm_of = lambda k: defn[k]['n'] if k in defn else k
flag_re = '(?:goto_if_(?:un)?set|call_if_(?:un)?set)\\s+(FLAG_\\w+)'
disabled = 0
berry_trees = 0
for dn, mj in maps.items():
    if dn not in T.listed:
        continue
    mid = mj.get('id')
    for e in mj.get('object_events', []):
        it = e.get('trainer_sight_or_berry_tree_id')
        if not isinstance(it, str):
            continue
        if it.startswith('BERRY_TREE'):
            berry_trees += 1
        elif it.startswith('ITEM_') and 'FindItem' in str(e.get('script')) and canon(it) in universe:
            if T.off_flag(e.get('flag')):
                disabled += 1
            else:
                acq[canon(it)].append({'how': 'pickup', 'map': mid, 'x': e.get('x'), 'y': e.get('y'), 'flag': e.get('flag')})
    for e in mj.get('bg_events', []):
        if e.get('type') == 'hidden_item' and canon(e.get('item', '')) in universe:
            if T.off_flag(e.get('flag')):
                disabled += 1
            else:
                acq[canon(e['item'])].append({'how': 'hidden', 'map': mid, 'x': e.get('x'), 'y': e.get('y'), 'flag': e.get('flag'), 'qty': e.get('quantity')})
unclassified, unreachable, ambiguous, ignored = ([], [], [], 0)
cond_n = 0
for n, l in labels.items():
    body = l['text']
    hits = {t for t in tok.findall(body) if t.startswith('ITEM_') and canon(t) in universe}
    if not hits:
        continue
    if n not in reach:
        unreachable.extend(((canon(t), n) for t in hits))
        continue
    org = T.origin(n)
    if not org or len(org) > 3:
        ambiguous.append((n, sorted(org)[:4]))
        continue
    seen_l, front, below = ({n}, [n], [body])
    for _ in range(4):
        nxt = []
        for x in front:
            for t2 in set(tok.findall(labels[x]['text'])):
                if t2 in labels and t2 not in seen_l:
                    seen_l.add(t2)
                    nxt.append(t2)
                    below.append(labels[t2]['text'])
        front = nxt
    below = '\n'.join(below)
    anc = [body] + [labels[p]['text'] for p in parents.get(n, ()) if p in reach]
    flags = sorted({f for a in anc for f in re.findall(flag_re, a)})
    badge = any((re.search('setflag\\s+FLAG_BADGE\\d+_GET', a) for a in anc))
    for t in sorted(hits):
        k = canon(t)
        lines = [ln for ln in body.splitlines() if re.search('\\b%s\\b' % t, ln)]
        if all((re.match('\\s*(?:checkitem\\w*|bufferitemname|removeitem|\\.2byte|compare)\\b', ln) for ln in lines)):
            ignored += 1
            continue
        how, extra = (None, {})
        verb = '(?:giveitem\\w*|additem|finditem)\\s+(?:\\w+\\s*,\\s*)?%s\\b' % t
        mv = re.search('setvar\\s+(VAR_\\w+)\\s*,\\s*%s\\b' % t, body)
        rc, rm, ri = (re.search('removecoins\\s+(\\w+)', body), re.search('removemoney\\s+(\\w+)', body), re.search('removeitem\\s+(ITEM_\\w+)', body))
        if re.search(verb, body) or (mv and re.search('(?:additem|giveitem\\w*)\\s+(?:\\w+\\s*,\\s*)?%s\\b' % mv.group(1), below)):
            if re.search('finditem\\s+%s\\b' % t, body):
                how = 'pickup'
            elif rc and T.rv(rc.group(1)) is not None:
                how, extra = ('coins', {'coins': T.rv(rc.group(1))})
            elif rm and T.rv(rm.group(1)) is not None:
                how, extra = ('sale', {'price': T.rv(rm.group(1))})
            elif ri:
                how, extra = ('exchange', {'give': canon(ri.group(1))})
            else:
                how, extra = ('gift', {'note': 'Gym Leader reward' if badge else ''})
        elif re.search('setvar\\s+VAR_TEMP_1\\s*,\\s*%s\\b' % t, body) and re.search('setvar\\s+VAR_TEMP_2\\s*,\\s*\\w+', body):
            c = T.rv(re.search('setvar\\s+VAR_TEMP_2\\s*,\\s*(\\w+)', body).group(1))
            if c is not None:
                how, extra = ('coins', {'coins': c})
        if not how:
            unclassified.append((k, n, l['file'], (lines[0].strip() if lines else '')[:70]))
            continue
        cond_n += bool(flags)
        for dn in org:
            acq[k].append(dict({'how': how, 'map': T.map_id.get(dn), 'cond': flags, 'npc': T.npc_for(n, dn) if how == 'gift' else ''}, **extra))
tables, tbl_summary = ([], collections.Counter())
RW = re.compile('(pwt|contest|frontier|pyramid|pike|tower|lottery|safari|trainer_hill|game_corner|prize|reward|battle_tent|daycare)')
for p in sorted((UP / 'src').glob('**/*.c')):
    s = strip_c(txt(p))
    for m in re.finditer('(\\w+)\\s*\\[[^\\]]*\\]\\s*=\\s*\\{', s):
        b = block(s, m.end() - 1)
        its = [canon(t) for t in re.findall('\\bITEM_\\w+', b) if canon(t) in universe]
        if its:
            tbl_summary[p.name] += 1
            if RW.search(p.name):
                for it in dict.fromkeys(its):
                    acq[it].append({'how': 'reward_table', 'file': p.name, 'table': m.group(1), 'map': None})
shops, lists = ([], {})
order = list(labels)
terminated = re.compile('\\.2byte\\s+(?:ITEM_NONE|0)\\b|^\\s*(?:release|end)\\b', re.M)

def inventory(lab):
    items, i, guard = ([], order.index(lab), 0)
    while guard < 6 and i < len(order):
        guard += 1
        t = labels[order[i]]['text']
        for m in re.finditer('\\.2byte\\s+(\\w+)', t):
            if m.group(1) in ('ITEM_NONE', '0'):
                return items
            items.append(canon(m.group(1)))
        if terminated.search(re.sub('\\.2byte\\s+\\w+', '', t)) or terminated.search(t):
            return items
        i += 1
        if i < len(order) and labels[order[i]]['file'] != labels[order[i - 1]]['file']:
            break
    return items
for n, l in labels.items():
    for m in re.finditer('^\\s*(pokemart\\w*)\\s+(\\w+)', l['text'], re.M):
        kind, lab = m.groups()
        if lab not in labels:
            unresolved.append(('shop list', lab))
            continue
        org = T.origin(n) if n in reach else set()
        if not org:
            unreachable.append((lab, n))
            continue
        its = inventory(lab)
        lists[lab] = its
        flags = sorted({f for a in [l['text']] + [labels[p]['text'] for p in parents.get(n, ()) if p in reach] for f in re.findall(flag_re, a)})
        for dn in org:
            shops.append({'script': n, 'list': lab, 'kind': kind, 'map': T.map_id.get(dn), 'npc': T.npc_for(n, dn), 'cond': flags, 'items': its})
dyn = [str(p.relative_to(UP)) for p in sorted((UP / 'src').glob('shop_criteria*')) + sorted((UP / 'include').glob('shop_criteria*'))]
buy = {}
for s in shops:
    for it in s['items']:
        if it in universe and defn[it]['price']:
            buy[it] = defn[it]['price']
cats = {}
evo_items = set(evo_use)

def category(k, d):
    f, up = (d['f'], ' '.join((d['f'].get(x, '') for x in ('pocket', 'sortType', 'type', 'holdEffect'))).upper())
    n = d['n']
    if 'MEGA' in up or any((m['item'] == k for m in mega)):
        return 'Mega Stones'
    if 'Z_CRYSTAL' in up or n.endswith(' Z'):
        return 'Z-Crystals'
    if 'TERA_SHARD' in k:
        return 'Tera Shards'
    if 'FOSSIL' in up:
        return 'Fossils'
    if 'POKE_BALL' in up:
        return 'Poké Balls'
    if 'BERR' in up:
        return 'Berries'
    if 'KEY_ITEM' in up:
        return 'Key Items'
    if 'MINT' in up or n.endswith(' Mint'):
        return 'Nature Mints'
    if 'EVOLUTION_STONE' in up or (k in evo_items and n.endswith('Stone')):
        return 'Evolution Stones'
    if k in evo_items:
        return 'Evolution Items'
    if re.search('VITAMIN|STAT_BOOST|PP_MAX|PP_UP', up):
        return 'Vitamins'
    if re.search('HEALTH|STATUS|REVIVE|PP_RECOVER|MEDICINE|HEAL', up):
        return 'Medicine'
    if re.search('X_ITEM|BATTLE', up):
        return 'Battle Items'
    if f.get('holdEffect') not in (None, 'HOLD_EFFECT_NONE'):
        return 'Held Items'
    if re.search('SELLABLE|TREASURE', up):
        return 'Treasures'
    return 'Other'
rows, raw_cat = ([], collections.defaultdict(collections.Counter))
for k in universe:
    d = defn[k]
    cats[k] = category(k, d)
    raw_cat[cats[k]][d['f'].get('sortType', d['f'].get('pocket', '-'))] += 1
site.joinpath('items').mkdir(parents=True, exist_ok=True)
unsellable = lambda d: d['f'].get('importance', '0') not in ('0', None) or not d['price']
for k in sorted(universe, key=lambda x: defn[x]['n']):
    d = defn[k]
    recs = []
    for a in acq.get(k, []):
        w = T.where(a['map']) if a.get('map') else {}
        recs.append(dict(a, region=w.get('region'), place=w.get('place'), sub=w.get('sub'), link=w.get('link')))
    shp = [s for s in shops if k in s['items']]
    detail = {'k': k, 'n': d['n'], 'cat': cats[k], 'd': d['d'], 'buy': buy.get(k), 'sell': None if unsellable(d) or not sell_div else d['price'] // sell_div, 'hold': {'effect': d['f'].get('holdEffect'), 'param': d['f'].get('holdEffectParam')} if d['f'].get('holdEffect') not in (None, 'HOLD_EFFECT_NONE') else None,
              'acq': recs, 'shops': [{'script': s['script'], 'map': s['map'], 'cond': s['cond'], 'list': s['list']} for s in shp],
              'held_by': held.get(k, []), 'evo': evo_use.get(k, []), 'mega': [m for m in mega if m['item'] == k], 'mega_unlock': 'mega_ring' if cats[k] == 'Mega Stones' and any((str(a.get('flag', '')).startswith('FLAG_SFR_ITEM_') for a in acq.get(k, []))) else None}
    (site / 'items' / (k + '.json')).write_text(json.dumps(detail, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    regs = sorted({r['region'] for r in recs if r.get('region')} | {T.where(s['map'])['region'] for s in shp if s['map']})
    rows.append({'k': k, 'n': d['n'], 'c': cats[k], 'd': d['d'], 'b': buy.get(k), 'r': regs})
(site / 'items.json').write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
(site / 'shops.json').write_text(json.dumps({'shops': shops, 'dynamic_sources': dyn}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
has_acq = lambda k: bool(acq.get(k) or [s for s in shops if k in s['items']] or [h for h in held.get(k, []) if h['wild']])
megas = [k for k in universe if cats[k] == 'Mega Stones']
ev_lines = [(l.strip()) for p in (UP / 'src/event_object_movement.c',) for l in txt(p).splitlines() if 'MEGA_RING' in l or 'SFR_ITEM' in l][:12]
L = ['# Items and Shops Report', '', '## Definitions', '- Definitions in src/data/items.h: %d (duplicates skipped: %d); machines excluded: %d; placeholders and internal excluded: %d %s' % (len(defn), dup_defs, machines_n, len(excluded), excluded[:8]), '- Player-facing items: %d' % len(universe), '- Counts by category: ' + json.dumps(dict(collections.Counter(cats.values()))), '- Raw sort type per category (to refine groups): ' + json.dumps({c: dict(v.most_common(5)) for c, v in raw_cat.items()}),
     '- Sell price rule: I_SELL_VALUE_FRACTION = %s; unresolved prices: %d %s' % (sell_div, len(unresolved), unresolved[:8]),
     '', '## Acquisition', '- Items with a confirmed method: %d; without: %d' % (sum((has_acq(k) for k in universe)), sum((not has_acq(k) for k in universe))),
     '- Methods: ' + json.dumps(dict(collections.Counter((a['how'] for v in acq.values() for a in v)))), '- Disabled events skipped: %d; berry tree sites found (item not resolved): %d; scripts with conditions: %d' % (disabled, berry_trees, cond_n),
     '- Unclassified item scripts (%d): %s' % (len(unclassified), json.dumps(unclassified[:40])), '- Unreachable item scripts: %d; scripts with unclear location: %d %s' % (len(unreachable), len(ambiguous), json.dumps(ambiguous[:8])),
     '- C item tables by file (reward-like files recorded, others not): ' + json.dumps(dict(tbl_summary.most_common(25))),
     '', '## Mega Stones', '- Defined: %d; with confirmed acquisition: %d; without: %d %s' % (len(megas), sum((has_acq(k) for k in megas)), sum((not has_acq(k) for k in megas)), [nm_of(k) for k in megas if not has_acq(k)][:60]),
     '- Mega Evolution item links read from form_change_tables.h: %d; other item-triggered form changes: %s' % (len(mega), dict(other_form)),
     '- Stones with more than one visible pickup (review for disabled duplicates): ' + json.dumps([(nm_of(k), [(T.where(a['map'])['place'], a.get('flag')) for a in acq[k] if a['how'] == 'pickup']) for k in megas if sum((a['how'] == 'pickup' for a in acq.get(k, []))) > 1]),
     '- Unlock logic in event_object_movement.c: ' + json.dumps(ev_lines),
     '', '## Held items', '- Wild held-item records: %d (with a confirmed encounter: %d)' % (sum((len(v) for v in held.values())), sum((h['wild'] for v in held.values() for h in v))), '- SetWildMonHeldItem numeric literals: %s; CanFirstMonBoostHeldItemRarity: %s' % (re.findall('\\b\\d+\\b', fn['SetWildMonHeldItem'])[:30], re.findall('\\b\\d+\\b', fn['CanFirstMonBoostHeldItemRarity'])[:30]), '- Rates used: ' + json.dumps(RATES),
     '', '## Shops', '- Shop script records: %d; distinct inventory lists: %d; empty lists: %d' % (len(shops), len(lists), sum((not v for v in lists.values()))), '- Shops by region: ' + json.dumps(dict(collections.Counter((T.where(s['map'])['region'] for s in shops if s['map'])))), '- Dynamic inventory sources not parsed: ' + json.dumps(dyn),
     '- Shop script conditions found as raw flags only: %d' % sum((bool(s['cond']) for s in shops))]
for dyn_f in dyn[:2]:
    L.append('- Excerpt of %s: %s' % (dyn_f, json.dumps(txt(UP / dyn_f)[:1500])))
L += ['', '## Verification examples']
for nm in ['Fire Stone', 'Linking Cord', 'Charizardite X', 'Charizardite Y', 'Lucarionite', 'Gardevoirite', 'Metagrossite', 'Master Ball', 'Leftovers', 'Ability Patch', 'Rare Candy', 'Moon Stone', 'Metal Coat', "King's Rock"]:
    ks = [k for k in universe if defn[k]['n'].lower() == nm.lower()]
    for k in ks:
        d = json.loads((site / 'items' / (k + '.json')).read_text(encoding='utf-8'))
        L.append('- %s [%s] base price %s, sell %s, buy %s: %s; shops %s; wild holders %d; evolves %d' % (nm, d['cat'], defn[k]['price'], d['sell'], d['buy'], json.dumps([(a['how'], a.get('place'), a.get('sub'), a.get('region'), a.get('flag'), a.get('give'), a.get('coins')) for a in d['acq']][:8]), json.dumps([(s['script'], s['cond']) for s in d['shops']][:6]), sum((h['wild'] for h in d['held_by'])), len(d['evo'])))
    if not ks:
        L.append('- %s: no definition found' % nm)
(root / 'ITEM_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
