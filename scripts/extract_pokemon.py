#!/usr/bin/env python3
"""Static parse of upstream gen_*_families.h into public/data/pokemon.json.
No upstream code is executed. Records that fail to parse are reported, never dropped silently."""
import json, re, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
meta = json.loads((root / 'public/data/meta.json').read_text())
COMMIT = meta['upstream_commit']
REL = 'src/data/pokemon/species_info/'
FAM = root / '.upstream' / REL
START = re.compile(r'^\s*\[(SPECIES_\w+)\]\s*=\s*(\{)?\s*$')
ALIAS = re.compile(r'^\s*\[(SPECIES_\w+)\]\s*=\s*(\w+)\s*,?\s*$')
DEF = re.compile(r'^#define\s+(\w+)\s*\\\s*$')
COND = re.compile(r'^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)$')
STATS = ['baseHP', 'baseAttack', 'baseDefense', 'baseSpeed', 'baseSpAttack', 'baseSpDefense']
STR = re.compile(r'"(?:[^"\\]|\\.)*"')


def balanced(text, i):
    depth = 0
    for k in range(i, len(text)):
        c = text[k]
        if c in '({':
            depth += 1
        elif c in ')}':
            depth -= 1
            if depth == 0:
                return k
    return -1


def block_end(lines, i):
    depth, seen = 0, False
    for j in range(i, len(lines)):
        s = STR.sub('""', lines[j]).split('//')[0]
        depth += s.count('{') - s.count('}')
        if '{' in s:
            seen = True
        if seen and depth <= 0:
            return j
    return -1


def first(rx, text):
    m = re.search(rx, text)
    return m.group(1).strip() if m else None


def args(s):
    return [a.strip() for a in s.split(',') if a.strip()] if s else []


def parse_evos(text):
    k = text.find('EVOLUTION(')
    if k < 0:
        return []
    o = text.index('(', k)
    e = balanced(text, o)
    if e < 0:
        return [{'method': None, 'param': None, 'target': None, 'raw': 'UNPARSED'}]
    inner = text[o + 1:e]
    out, i = [], 0
    while True:
        a = inner.find('{', i)
        if a < 0:
            break
        b = balanced(inner, a)
        if b < 0:
            break
        raw = inner[a + 1:b]
        conds, head = None, raw
        c = raw.find('CONDITIONS(')
        if c >= 0:
            co = raw.index('(', c)
            ce = balanced(raw, co)
            conds = raw[co + 1:ce].strip() if ce > 0 else None
            head = raw[:c]
        t = args(head)
        out.append({'method': t[0] if t else None, 'param': t[1] if len(t) > 1 else None,
                    'target': t[2] if len(t) > 2 else None, 'conditions_raw': conds,
                    'raw': ' '.join(raw.split())})
        i = b + 1
    return out


def parse_block(ident, body, gen, fname, start, end, conds):
    stats, stats_raw = {}, {}
    for k in STATS:
        v = first(r'\.' + k + r'\s*=\s*([^,]+),', body)
        if v is not None and v.isdigit():
            stats[k] = int(v)
        else:
            stats[k] = None
            if v is not None:
                stats_raw[k] = v
    rec = {
        'id': ident,
        'family_file_generation': gen,
        'name': first(r'\.speciesName\s*=\s*_\("((?:[^"\\]|\\.)*)"\)', body),
        'natDexNum': first(r'\.natDexNum\s*=\s*(\w+)', body),
        'stats': stats,
        'stats_raw': stats_raw,
        'bst': sum(stats.values()) if all(v is not None for v in stats.values()) else None,
        'types': args(first(r'\.types\s*=\s*MON_TYPES\(([^)]*)\)', body)),
        'abilities': args(first(r'\.abilities\s*=\s*\{([^}]*)\}', body)),
        'catchRate': first(r'\.catchRate\s*=\s*([^,]+),', body),
        'genderRatio': first(r'\.genderRatio\s*=\s*([^,]+),', body),
        'eggGroups': args(first(r'MON_EGG_GROUPS\(([^)]*)\)', body)),
        'evolutions': parse_evos(body),
        'preprocessor_conditions': list(conds),
        'obtainability': 'requires_manual_review',
        'source': {'file': REL + fname, 'line_start': start, 'line_end': end, 'commit': COMMIT},
        '_body': body,
    }
    miss = [k for k in ('name', 'natDexNum', 'types', 'abilities') if not rec[k]]
    miss += [k for k in STATS if stats[k] is None]
    rec['missing_fields'] = miss
    return rec


files = sorted(FAM.glob('gen_*_families.h'))
texts = {f: f.read_text(encoding='utf-8', errors='replace').splitlines() for f in files}

macros = {}
for f, lines in texts.items():
    j = 0
    while j < len(lines):
        m = DEF.match(lines[j])
        if not m:
            j += 1
            continue
        k, body = j + 1, []
        while k < len(lines):
            s = lines[k].rstrip()
            body.append(s[:-1] if s.endswith('\\') else s)
            if not s.endswith('\\'):
                break
            k += 1
        macros[m.group(1)] = ('\n'.join(body), f.name, j + 1, k + 1)
        j = k + 1

species, problems = [], []
for f in files:
    gen = int(re.search(r'gen_(\d+)', f.name).group(1))
    lines = texts[f]
    stack, i = [], 0
    while i < len(lines):
        m = COND.match(lines[i])
        if m:
            kind, rest = m.group(1), m.group(2).strip()
            if kind in ('if', 'ifdef', 'ifndef'):
                stack.append(kind + ' ' + rest)
            elif kind in ('elif', 'else') and stack:
                stack[-1] = kind + ' ' + rest + ' (after: ' + stack[-1] + ')'
            elif kind == 'endif' and stack:
                stack.pop()
            i += 1
            continue
        m = START.match(lines[i])
        if m:
            end = block_end(lines, i)
            if end < 0:
                problems.append({'file': REL + f.name, 'line': i + 1, 'id': m.group(1), 'error': 'unbalanced braces'})
                i += 1
                continue
            body = '\n'.join(lines[i:end + 1])
            try:
                species.append(parse_block(m.group(1), body, gen, f.name, i + 1, end + 1, stack))
            except Exception as ex:
                problems.append({'file': REL + f.name, 'line': i + 1, 'id': m.group(1), 'error': repr(ex)})
            i = end + 1
            continue
        m = ALIAS.match(lines[i])
        if m:
            if m.group(2) in macros:
                mb, mf, ms, me = macros[m.group(2)]
                try:
                    rec = parse_block(m.group(1), mb, gen, mf, ms, me, stack)
                    rec['alias'] = {'file': REL + f.name, 'line': i + 1, 'macro': m.group(2)}
                    species.append(rec)
                except Exception as ex:
                    problems.append({'file': REL + f.name, 'line': i + 1, 'id': m.group(1), 'error': repr(ex)})
            else:
                problems.append({'file': REL + f.name, 'line': i + 1, 'id': m.group(1), 'error': 'alias target is not a known macro: ' + m.group(2)})
        i += 1

examples = []
for s in species:
    if s['missing_fields'] and len(examples) < 4:
        examples.append({'id': s['id'], 'missing': s['missing_fields'], 'source': s['source'],
                         'snippet': s['_body'].splitlines()[:45]})
for s in species:
    s.pop('_body', None)

out = root / 'public' / 'data'
out.mkdir(parents=True, exist_ok=True)
(out / 'pokemon.json').write_text(json.dumps({'upstream_commit': COMMIT, 'count': len(species), 'species': species}, indent=1))
(out / 'extraction_problems.json').write_text(json.dumps(problems, indent=1))
(out / 'missing_examples.json').write_text(json.dumps(examples, indent=1))
print('species', len(species), 'macros', len(macros), 'problems', len(problems))
