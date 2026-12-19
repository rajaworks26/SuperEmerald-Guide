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
for extra in (src, txt(UP / 'include/item.h')):
    for m in re.finditer('^\\s*#\\s*define\\s+([A-Za-z_]\\w*)\\s+(\\S.*?)\\s*$', extra, re.M):
        T.defs.setdefault(m.group(1), m.group(2))
if 'TREASURE_FACTOR' in T.defs:
    try:
        T.defs['TREASURE_FACTOR'] = str(evp(T.defs['TREASURE_FACTOR']))
    except Exception:
        unresolved.append(('TREASURE_FACTOR', T.defs['TREASURE_FACTOR']))
sell_div = None
try:
    sell_div = evp(T.defs['ITEM_SELL_FACTOR'])
except Exception:
    unresolved.append(('ITEM_SELL_FACTOR', T.defs.get('ITEM_SELL_FACTOR')))

def field(b, name):
    m = re.search('\\.%s\\s*=\\s*' % name, b)
    if not m:
        return None
    d, j = (0, m.end())
    while j < len(b) and not (b[j] in ',}' and d == 0):
        d += (b[j] == '(') - (b[j] == ')')
        j += 1
    return b[m.end():j].strip()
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
    pe = field(b, 'price')
    d['price'] = None
    if pe is not None:
        try:
            d['price'] = evp(pe)
        except Exception:
            unresolved.append((k, pe[:60]))
    d['raw_d'] = d['d']
    if re.search('(?i)placeholder|todo|tbd|dummy|\\?\\?\\?|lorem', d['d']):
        d['d'] = ''
    if k in defn:
        dup_defs += 1
        continue
    defn[k] = d
isma = lambda k: 'TM_HM' in defn[k]['f'].get('pocket', '') or (not defn[k]['f'].get('pocket') and bool(re.match('ITEM_(TM|HM)(_|\\d)', k)))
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
raw_mega, other_form, self_links = (set(), collections.Counter(), 0)
for sp, (c, r, ft) in spec.items():
    for e in re.finditer('\\{\\s*(FORM_CHANGE_\\w+)\\s*,\\s*(SPECIES_\\w+)\\s*(?:,\\s*([^}]*))?\\}', tabs.get(ft, '')):
        it = re.search('ITEM_\\w+', e.group(3) or '')
        if it and 'MEGA' in e.group(1):
            if sp == e.group(2):
                self_links += 1
            else:
                raw_mega.add((sp, e.group(2), canon(it.group(0))))
        elif it:
            other_form[e.group(1)] += 1
forms_of = {t for _, t, _ in raw_mega}
mega = [{'base': b_, 'form': t, 'item': i} for b_, t, i in sorted(raw_mega) if b_ not in forms_of]
pc = txt(UP / 'src/pokemon.c')
fn = {}
for name in ('SetWildMonHeldItem', 'CanFirstMonBoostHeldItemRarity'):
    m = re.search('\\b%s\\s*\\([^)]*\\)\\s*\\{' % name, pc)
    fn[name] = block(pc, m.end() - 1) if m else ''
m_no, m_nr = (re.search('chanceNoItem\\s*=\\s*\\w+\\s*\\?\\s*(\\d+)\\s*:\\s*(\\d+)', pc), re.search('chanceNotRare\\s*=\\s*\\w+\\s*\\?\\s*(\\d+)\\s*:\\s*(\\d+)', pc))
boost_abilities = sorted(set(re.findall('ABILITY_\\w+', fn['CanFirstMonBoostHeldItemRarity'])))
skip_types = []
bm = txt(UP / 'src/battle_main.c')
if 'SetWildMonHeldItem();' in bm:
    skip_types = sorted(set(re.findall('BATTLE_TYPE_\\w+', bm[max(0, bm.find('SetWildMonHeldItem();') - 250):bm.find('SetWildMonHeldItem();')])))
RATES = None
if m_no and m_nr:
    n0, n1, r0, r1 = (int(m_no.group(1)), int(m_no.group(2)), int(m_nr.group(1)), int(m_nr.group(2)))
    RATES = {'common': r1 - n1, 'rare': 100 - r1, 'boosted_common': r0 - n0, 'boosted_rare': 100 - r0, 'identical': 100, 'boost_abilities': boost_abilities, 'skipped_battle_types': skip_types}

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
        held[c].append({'k': sp, 'slot': 'common', 'pct': (RATES or {}).get('common'), 'boosted': (RATES or {}).get('boosted_common'), 'wild': w})
    if r in universe:
        held[r].append({'k': sp, 'slot': 'rare', 'pct': (RATES or {}).get('rare'), 'boosted': (RATES or {}).get('boosted_rare'), 'wild': w})
acq = collections.defaultdict(list)
nm_of = lambda k: defn[k]['n'] if k in defn else k
flag_re = '(?:goto_if_(?:un)?set|call_if_(?:un)?set)\\s+(FLAG_\\w+)'
disabled = 0
berry_trees = 0
trees = []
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
            trees.append((it, mid, e.get('x'), e.get('y')))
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
soil_trees, bad_trees = (0, [])

def berry_item(tree):
    toks = [t for t in tree[len('BERRY_TREE_'):].split('_') if not t.isdigit()]
    if 'SOIL' in toks:
        return None
    for i in range(len(toks)):
        cand_ = canon('ITEM_' + '_'.join(toks[i:]) + '_BERRY')
        if cand_ in universe:
            return cand_
    return False
for tr, mid, x, y in trees:
    bi = berry_item(tr)
    if bi is None:
        soil_trees += 1
    elif bi is False:
        bad_trees.append(tr)
    else:
        acq[bi].append({'how': 'berry_tree', 'map': mid, 'x': x, 'y': y, 'flag': None})
corpus = ''.join((txt(UP / q_) for q_ in ('src/berry.c', 'src/new_game.c', 'src/berry_tree.c'))) + ''.join((txt(p_) for p_ in sorted((UP / 'data/scripts').glob('**/*.inc'))))
tree_refs = {t_: corpus.count(t_) for t_ in set(bad_trees)}
referenced = sorted((t_ for t_, v_ in tree_refs.items() if v_))
planting = sorted((t_ for t_, v_ in tree_refs.items() if not v_))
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
        if all((re.match('\\s*(?:checkitem\\w*|bufferitemname|removeitem|\\.2byte|compare|seteventmon|setwildbattle|givemon)\\b', ln) for ln in lines)):
            ignored += 1
            continue
        sv = re.search('setvar\\s+(VAR_\\w+)\\s*,\\s*%s\\b' % t, body)
        if sv and re.search('removeitem\\s+%s\\b' % sv.group(1), below) and not re.search('(?:additem|giveitem\\w*)\\s+(?:\\w+\\s*,\\s*)?%s\\b' % sv.group(1), below):
            ignored += 1
            continue
        how, extra = (None, {})
        bpm = re.search('setitemandprice\\s+%s\\s*,\\s*(\\w+)' % t, body)
        if bpm and T.rv(bpm.group(1)) is not None and 'TakeFrontierBattlePoints' in below + ''.join((labels[x]['text'] for x in labels if labels[x]['file'] == l['file'])):
            how, extra = ('bp', {'bp': T.rv(bpm.group(1))})
        verb = '(?:giveitem\\w*|additem|finditem)\\s+(?:\\w+\\s*,\\s*)?%s\\b' % t
        mv = re.search('setvar\\s+(VAR_\\w+)\\s*,\\s*%s\\b' % t, body)
        rc, rm = (re.search('removecoins\\s+(\\w+)', body), re.search('removemoney\\s+(\\w+)', body))
        scope = body + '\n' + '\n'.join(anc) + '\n' + below
        gives, seen_g = ([], set())
        for rmi in re.finditer('removeitem\\s+(\\w+)\\s*(?:,\\s*(\\w+))?', below):
            arg = rmi.group(1)
            if arg.startswith('VAR_'):
                vv = re.search('setvar\\s+%s\\s*,\\s*(ITEM_\\w+)' % arg, scope)
                arg = vv.group(1) if vv else None
            key_ = (canon(arg) if arg else None, T.rv(rmi.group(2)) if rmi.group(2) else 1)
            if key_ in seen_g or (arg and canon(arg) == k):
                continue
            seen_g.add(key_)
            gives.append({'item': key_[0], 'qty': key_[1] if arg else None})
        if how:
            pass
        elif re.search(verb, body) or (mv and re.search('(?:additem|giveitem\\w*)\\s+(?:\\w+\\s*,\\s*)?%s\\b' % mv.group(1), below)):
            if re.search('finditem\\s+%s\\b' % t, body):
                how = 'pickup'
            elif rc and T.rv(rc.group(1)) is not None:
                how, extra = ('coins', {'coins': T.rv(rc.group(1))})
            elif rm and T.rv(rm.group(1)) is not None:
                how, extra = ('sale', {'price': T.rv(rm.group(1))})
            elif gives:
                how, extra = ('exchange', {'give': gives})
            else:
                how, extra = ('gift', {'note': 'Gym Leader reward' if badge else ''})
        elif re.search('setvar\\s+VAR_TEMP_1\\s*,\\s*%s\\b' % t, body) and re.search('setvar\\s+VAR_TEMP_2\\s*,\\s*\\w+', body):
            c = T.rv(re.search('setvar\\s+VAR_TEMP_2\\s*,\\s*(\\w+)', body).group(1))
            if c is not None:
                how, extra = ('coins', {'coins': c})
        if not how:
            bl = body.splitlines()
            ix = next((i_ for i_, x_ in enumerate(bl) if re.search('\\b%s\\b' % t, x_)), 0)
            unclassified.append((k, n, l['file'], (lines[0].strip() if lines else '')[:70], (bl[ix + 1].strip() if ix + 1 < len(bl) else '')[:50]))
            continue
        cond_n += bool(flags)
        for dn in org:
            acq[k].append(dict({'how': how, 'map': T.map_id.get(dn), 'cond': flags, 'npc': T.npc_for(n, dn) if how == 'gift' else ''}, **extra))
event_mons = 0
for n, l in labels.items():
    for em in re.finditer('(seteventmon|setwildbattle|givemon)\\s+(SPECIES_\\w+)\\s*,\\s*[^,\\n]+,\\s*(ITEM_\\w+)', l['text']):
        gm_ = em.group(1) == 'givemon'
        it = canon(em.group(3))
        if it not in universe or n not in reach:
            continue
        event_mons += 1
        for dn in T.origin(n):
            acq[it].append({'how': 'gift_pokemon' if gm_ else 'event_pokemon', 'species': em.group(2), 'map': T.map_id.get(dn), 'cond': [], 'npc': ''})
            held[it].append({'k': em.group(2), 'slot': 'gift' if gm_ else 'event', 'pct': 100, 'boosted': 100, 'wild': False, 'event': not gm_, 'gift': gm_, 'map': T.map_id.get(dn)})
tables, tbl_summary, cand = ([], collections.Counter(), collections.defaultdict(list))
contest_n = 0
RW = re.compile('(pwt|contest|frontier|pyramid|pike|tower|lottery|safari|trainer_hill|game_corner|prize|reward|battle_tent|daycare)')
for p in sorted((UP / 'src').glob('**/*.c')):
    s = strip_c(txt(p))
    for m in re.finditer('(\\w+)\\s*\\[[^\\]]*\\]\\s*=\\s*\\{', s):
        b = block(s, m.end() - 1)
        its = [canon(t) for t in re.findall('\\bITEM_\\w+', b) if canon(t) in universe]
        if its:
            tbl_summary[p.name] += 1
            used = len(re.findall('\\b%s\\s*\\[' % re.escape(m.group(1)), s)) >= 2
            if p.name in ('bug_contest.c', 'se_pwt.c') and used and re.search('Reward|Prize', m.group(1)):
                src_name = 'Bug-Catching Contest' if p.name == 'bug_contest.c' else 'Pokémon World Tournament'
                des = re.findall('\\[(\\w+)\\]\\s*=\\s*(ITEM_\\w+)', b)
                pl = re.search('(First|Second|Third|Fourth|Fifth)', m.group(1))
                for key_, it_ in (des or [(pl.group(1) + ' place' if pl else m.group(1), x_) for x_ in re.findall('\\bITEM_\\w+', b)]):
                    if canon(it_) in universe:
                        acq[canon(it_)].append({'how': 'event_reward', 'source': src_name, 'detail': key_ if not des else pretty(re.sub('^.*?CUP_', '', key_)), 'table': m.group(1), 'map': None})
                        contest_n += 1
            elif RW.search(p.name) and len(re.findall('\\b%s\\b' % re.escape(m.group(1)), s)) > 1:
                for it in dict.fromkeys(its):
                    cand[it].append({'file': p.name, 'table': m.group(1)})
shops, lists = ([], {})
order = list(labels)
terminated = re.compile('\\.2byte\\s+(?:ITEM_NONE|0)\\b|^\\s*(?:release|end)\\b', re.M)
CF = re.compile('^\\s*(goto|call)_if_(set|unset)\\s+(FLAG_\\w+)\\s*,\\s*(\\w+)')
CV = re.compile('^\\s*(goto|call)_if_(eq|ne|lt|le|gt|ge)\\s+(VAR_\\w+)\\s*,\\s*(\\w+)\\s*,\\s*(\\w+)')
CC = re.compile('^\\s*(goto|call)_if_(eq|ne|lt|le|gt|ge)\\s+(\\w+)\\s*$')
CP = re.compile('^\\s*compare\\s+(VAR_\\w+)\\s*,\\s*(\\w+)')
NEG = {'set': 'unset', 'unset': 'set', 'eq': 'ne', 'ne': 'eq', 'lt': 'ge', 'ge': 'lt', 'gt': 'le', 'le': 'gt'}

def cond_of(line, cmp):
    m = CF.match(line)
    if m:
        return (m.group(1), {'k': 'flag', 'n': m.group(3), 'op': m.group(2)}, m.group(4))
    m = CV.match(line)
    if m:
        return (m.group(1), {'k': 'var', 'n': m.group(3), 'op': m.group(2), 'v': m.group(4)}, m.group(5))
    m = CC.match(line)
    if m and cmp:
        return (m.group(1), {'k': 'var', 'n': cmp[0], 'op': m.group(2), 'v': cmp[1]}, m.group(3))
    return None
neg = lambda c_: dict(c_, op=NEG[c_['op']])

def entry_alts(n, depth=0, seen=()):
    if depth > 3:
        return [[]]
    alts = []
    for p in sorted(parents.get(n, ())):
        if p not in reach or p in seen:
            continue
        negs, cmp = ([], None)
        for ln in labels[p]['text'].splitlines():
            cp = CP.match(ln)
            if cp:
                cmp = (cp.group(1), cp.group(2))
            cc = cond_of(ln, cmp)
            if cc:
                verb, cd, tgt = cc
                if tgt == n:
                    alts.append((p, negs + [cd]))
                if verb == 'goto':
                    negs = negs + [neg(cd)]
                continue
            if re.match('\\s*(goto|call)\\s+%s\\b' % re.escape(n), ln):
                alts.append((p, list(negs)))
    out = []
    for p, cs in alts:
        for u in (entry_alts(p, depth + 1, seen + (n,)) if parents.get(p) else [[]])[:4]:
            out.append(u + cs)
    return out[:8] or [[]]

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
    lns = l['text'].splitlines()
    for li, ln in enumerate(lns):
        m = re.match('^\\s*(pokemart\\w*)\\s+(\\w+)', ln)
        if not m:
            continue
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
        negs, cmp = ([], None)
        for pl_ in lns[:li]:
            cp = CP.match(pl_)
            if cp:
                cmp = (cp.group(1), cp.group(2))
            cc = cond_of(pl_, cmp)
            if cc and cc[0] == 'goto':
                negs.append(neg(cc[1]))
        alts = []
        for a_ in entry_alts(n):
            full = []
            for cd_ in negs + a_:
                if cd_ not in full:
                    full.append(cd_)
            if full not in alts:
                alts.append(full)
        for dn in org:
            shops.append({'script': n, 'list': lab, 'kind': kind, 'deco': kind.startswith('pokemartdecoration'), 'map': T.map_id.get(dn), 'npc': T.npc_for(n, dn), 'alts': alts, 'items': its})
dyn = [str(p.relative_to(UP)) for p in sorted((UP / 'src').glob('shop_criteria*')) + sorted((UP / 'include').glob('shop_criteria*'))]
buy = {}
for s in [x for x in shops if not x['deco']]:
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
rm_ = re.search('VAR_SE_MEGA_RING_STATE[^\\n]*?(\\d+)\\s*=\\s*Mega Ring received', txt(UP / 'include/constants/vars.h'))
uses_ring = 'VAR_SE_MEGA_RING_STATE' in txt(UP / 'src/event_object_movement.c')
ring_unlock = {'k': 'var', 'n': 'VAR_SE_MEGA_RING_STATE', 'op': 'ge', 'v': rm_.group(1)} if rm_ and uses_ring else None
ring_n = 0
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
        r_ = dict(a, region=w.get('region'), place=w.get('place'), sub=w.get('sub'), link=w.get('link'))
        if cats[k] == 'Mega Stones' and a['how'] == 'pickup' and str(a.get('flag') or '').startswith('FLAG_SFR_ITEM_') and ring_unlock:
            r_['unlock'] = ring_unlock
            ring_n += 1
        recs.append(r_)
    shp = [s for s in shops if k in s['items'] and not s['deco']]
    detail = {'k': k, 'n': d['n'], 'cat': cats[k], 'd': d['d'], 'buy': buy.get(k), 'sell': None if unsellable(d) or not sell_div else d['price'] // sell_div, 'hold': {'effect': d['f'].get('holdEffect'), 'param': d['f'].get('holdEffectParam')} if d['f'].get('holdEffect') not in (None, 'HOLD_EFFECT_NONE') else None,
              'acq': recs, 'shops': [{'script': s['script'], 'map': s['map'], 'alts': s['alts'], 'list': s['list']} for s in shp],
              'held_by': held.get(k, []), 'evo': evo_use.get(k, []), 'mega': [m for m in mega if m['item'] == k], 'mega_unlock': ring_unlock if any(('unlock' in r_ for r_ in recs)) else None, 'candidates': cand.get(k, []), 'shop_criteria': d['f'].get('shopCriteriaFunc')}
    (site / 'items' / (k + '.json')).write_text(json.dumps(detail, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    regs = sorted({r['region'] for r in recs if r.get('region')} | {T.where(s['map'])['region'] for s in shp if s['map']})
    rows.append({'k': k, 'n': d['n'], 'c': cats[k], 'd': d['d'], 'b': buy.get(k), 'r': regs})
(site / 'items.json').write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
(site / 'shops.json').write_text(json.dumps({'shops': shops, 'dynamic_sources': dyn}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
has_acq = lambda k: bool(acq.get(k) or [s for s in shops if k in s['items']] or [h for h in held.get(k, []) if h['wild']])
megas = [k for k in universe if cats[k] == 'Mega Stones']
ev_lines = [(l.strip()) for p in (UP / 'src/event_object_movement.c',) for l in txt(p).splitlines() if 'MEGA_RING' in l or 'SFR_ITEM' in l][:12]
exch = [(nm_of(k), a_.get('give'), T.where(a_['map'])['place'] if a_.get('map') else None) for k in universe for a_ in acq.get(k, []) if a_['how'] == 'exchange']
cmds = collections.Counter((u[3].split()[0] if u[3].split() else '-' for u in unclassified))
stage = collections.defaultdict(list)
for s in shops:
    stage[(T.where(s['map'])['place'] if s['map'] else None, s['npc'])].append((s['list'], len(s['items']), s['alts'], s['deco']))
shop_pr = [k for k in universe if defn[k]['f'].get('shopCriteriaFunc')]
L = ['# Items and Shops Report', '', '## Definitions', '- Definitions in src/data/items.h: %d (duplicates skipped: %d); machines excluded by pocket: %d; placeholders and internal excluded: %d %s' % (len(defn), dup_defs, machines_n, len(excluded), excluded[:8]), '- Player-facing items: %d' % len(universe), '- Counts by category: ' + json.dumps(dict(collections.Counter(cats.values()))), '- Raw sort type per category (to refine groups): ' + json.dumps({c_: dict(v.most_common(5)) for c_, v in raw_cat.items()}),
     '- Sell factor ITEM_SELL_FACTOR = %s (GetItemSellPrice divides the buy price by it); unresolved price expressions: %d %s' % (sell_div, len(unresolved), unresolved[:12]),
     '- Items with a shopCriteriaFunc: %d %s' % (len(shop_pr), [nm_of(k) for k in shop_pr[:10]]),
     '- Descriptions hidden as placeholders: %s; raw text for the three under review: %s' % ([nm_of(k) for k in universe if defn[k]['raw_d'] and not defn[k]['d']], {nm_of(k): defn[k]['raw_d'] for k in universe if defn[k]['n'] in ('Choice Dumpling', 'Swap Snack', 'Twice-Spiced Radish')}),
     '', '## Acquisition', '- Items with a confirmed method: %d; without: %d' % (sum((has_acq(k) for k in universe)), sum((not has_acq(k) for k in universe))),
     '- Methods: ' + json.dumps(dict(collections.Counter((a_['how'] for v in acq.values() for a_ in v)))), '- Disabled events skipped: %d; scripts with conditions: %d' % (disabled, cond_n),
     '- Berry tree sites: %d (resolved to a berry from the constant name: %d; soil, planted by the player: %d; other constants with no initial berry found: %d)' % (berry_trees, berry_trees - soil_trees - len(bad_trees), soil_trees, len(bad_trees)),
     '- Unresolved tree constants referenced in berry.c, new_game.c or data scripts (%d): %s; never referenced there, so no initial berry exists in the source and they are treated as empty planting sites (%d): %s' % (len(referenced), referenced[:8], len(planting), planting[:6]),
     '- Battle Point purchases (setitemandprice with TakeFrontierBattlePoints): %d %s' % (sum((a_['how'] == 'bp' for v in acq.values() for a_ in v)), json.dumps([(nm_of(k), a_['bp']) for k in universe for a_ in acq.get(k, []) if a_['how'] == 'bp'][:20])),
     '- Contest and tournament rewards confirmed from tables indexed in their own file: %d %s' % (contest_n, json.dumps([(nm_of(k), a_['source'], a_['detail']) for k in universe for a_ in acq.get(k, []) if a_['how'] == 'event_reward'][:30])),
     '- Pokemon holding items from seteventmon, setwildbattle or givemon: %d' % event_mons,
     '- Item exchanges (%d): %s' % (len(exch), json.dumps(exch[:60])),
     '- Unclassified item scripts (%d), by first command %s, then by the following command %s: %s' % (len(unclassified), dict(cmds.most_common(12)), dict(collections.Counter((u[4].split()[0] if u[4].split() else '-' for u in unclassified)).most_common(12)), json.dumps(unclassified[:60])), '- Unreachable item scripts: %d; scripts with unclear location: %d %s' % (len(unreachable), len(ambiguous), json.dumps(ambiguous[:8])),
     '- C tables that name items, by file: ' + json.dumps(dict(tbl_summary.most_common(25))), '- Unconfirmed candidates (reward-like C table referenced in its own file; not counted as acquisition): %d items %s' % (len(cand), json.dumps({nm_of(k): v[:2] for k, v in list(cand.items())[:12]})),
     '', '## Mega Stones', '- Defined: %d; with confirmed acquisition: %d; without: %d %s' % (len(megas), sum((has_acq(k) for k in megas)), sum((not has_acq(k) for k in megas)), [nm_of(k) for k in megas if not has_acq(k)][:60]),
     '- Mega Evolution links: %d distinct (self-referencing entries discarded: %d)' % (len(mega), self_links), '- Other item-triggered form changes: %s' % dict(other_form),
     '- Stones with more than one visible pickup (review for disabled duplicates): ' + json.dumps([(nm_of(k), [(T.where(a_['map'])['place'], a_.get('flag')) for a_ in acq[k] if a_['how'] == 'pickup']) for k in megas if sum((a_['how'] == 'pickup' for a_ in acq.get(k, []))) > 1]),
     '- Mega Ring unlock: VAR_SE_MEGA_RING_STATE used in event_object_movement.c: %s; Mega Ring received value from vars.h: %s; applied to %d pickups' % (uses_ring, rm_.group(1) if rm_ else None, ring_n),
     '', '## Held items', '- Rates derived from pokemon.c: %s' % json.dumps(RATES), '- Records: %d (with a confirmed wild encounter: %d; event Pokemon: %d)' % (sum((len(v) for v in held.values())), sum((h['wild'] for v in held.values() for h in v)), sum((bool(h.get('event')) for v in held.values() for h in v))),
     '- Not applied: Compound Eyes and Super Luck are read from CanFirstMonBoostHeldItemRarity as %s; battle types that skip the roll in battle_main.c: %s; Altering Cave and other special encounters are not modelled' % (boost_abilities, skip_types),
     '', '## Shops', '- Shop script records: %d (decoration: %d); distinct inventory lists: %d; empty lists: %d' % (len(shops), sum((s['deco'] for s in shops)), len(lists), sum((not v for v in lists.values()))), '- Shops by region (excluding decoration): ' + json.dumps(dict(collections.Counter((T.where(s['map'])['region'] for s in shops if s['map'] and not s['deco'])))),
     '- Inventories per merchant with resolved branch conditions (merchant, list, count, alternatives): ' + json.dumps([(str(key), v) for key, v in stage.items() if len(v) > 1][:40]), '- Dynamic criteria source: src/shop_criteria.c defines only unused example criteria; per-item shopCriteriaFunc values are listed above', '- Dynamic inventory sources: ' + json.dumps(dyn)]
L += ['', '## Verification examples']
for nm in ['Fire Stone', 'Linking Cord', 'Charizardite X', 'Charizardite Y', 'Lucarionite', 'Gardevoirite', 'Metagrossite', 'Master Ball', 'Leftovers', 'Ability Patch', 'Rare Candy', 'Moon Stone', 'Metal Coat', "King's Rock"]:
    ks = [k for k in universe if defn[k]['n'].lower() == nm.lower()]
    for k in ks:
        d = json.loads((site / 'items' / (k + '.json')).read_text(encoding='utf-8'))
        L.append('- %s [%s] base price %s, sell %s, buy %s: %s; shops %s; wild holders %d; evolves %d' % (nm, d['cat'], defn[k]['price'], d['sell'], d['buy'], json.dumps([(a['how'], a.get('place'), a.get('sub'), a.get('region'), a.get('flag'), a.get('give'), a.get('coins')) for a in d['acq']][:8]), json.dumps([(s['script'], s['alts']) for s in d['shops']][:6]), sum((h['wild'] for h in d['held_by'])), len(d['evo'])))
    if not ks:
        L.append('- %s: no definition found' % nm)
(root / 'ITEM_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
