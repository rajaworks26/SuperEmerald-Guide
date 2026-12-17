#!/usr/bin/env python3
"""Static parse of upstream gen_*_families.h into public/data/pokemon.json.
Evaluates the C preprocessor conditions against upstream include/config headers (no upstream code is executed).
Records that fail to parse are reported, never dropped silently."""
import json, re, pathlib, sys

root = pathlib.Path(__file__).resolve().parent.parent
UP = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / '.upstream'
meta_f = root / 'public/data/meta.json'
COMMIT = json.loads(meta_f.read_text())['upstream_commit'] if meta_f.exists() else 'unknown'
REL = 'src/data/pokemon/species_info/'
FAM = UP / REL
STATS = ['baseHP', 'baseAttack', 'baseDefense', 'baseSpeed', 'baseSpAttack', 'baseSpDefense']
STR = re.compile(r'"(?:[^"\\]|\\.)*"')
DIRECTIVE = re.compile(r'^\s*#\s*(\w+)\s*(.*)$')
DEFINE = re.compile(r'^(\w+)(\(([^)]*)\))?\s*(.*)$', re.S)
START = re.compile(r'^\s*\[(SPECIES_\w+)\]\s*=\s*(\{)?\s*$')
ALIAS = re.compile(r'^\s*\[(SPECIES_\w+)\]\s*=\s*(\w+)\s*,?\s*$')
CALL = re.compile(r'^\s*\[(SPECIES_\w+)\]\s*=\s*(\w+)\s*\((.*)\)\s*,?\s*$')
TOKEN = re.compile(r'0[xX][0-9a-fA-F]+|\d+\.\d+[fF]?|\d+[uUlL]*|[A-Za-z_]\w*|&&|\|\||==|!=|<=|>=|<<|>>|[-+*/%<>!?:()~&|^]')
LEVELS = [['||'], ['&&'], ['|'], ['^'], ['&'], ['==', '!='], ['<', '>', '<=', '>='], ['<<', '>>'], ['+', '-'], ['*', '/', '%']]
OPS = {
    '||': lambda a, b: int(bool(a) or bool(b)), '&&': lambda a, b: int(bool(a) and bool(b)),
    '|': lambda a, b: int(a) | int(b), '^': lambda a, b: int(a) ^ int(b), '&': lambda a, b: int(a) & int(b),
    '==': lambda a, b: int(a == b), '!=': lambda a, b: int(a != b), '<': lambda a, b: int(a < b),
    '>': lambda a, b: int(a > b), '<=': lambda a, b: int(a <= b), '>=': lambda a, b: int(a >= b),
    '<<': lambda a, b: int(a) << int(b), '>>': lambda a, b: int(a) >> int(b),
    '+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b,
    '/': lambda a, b: (a // b if isinstance(a, int) and isinstance(b, int) else a / b) if b else 0,
    '%': lambda a, b: int(a) % int(b) if b else 0,
}


class Env:
    def __init__(self):
        self.defs = {'TRUE': '1', 'FALSE': '0'}
        self.fmacros = {}
        self.src = {}
        self.unresolved = set()
        self.cond_errors = []


class Ev:
    def __init__(self, env, depth=0):
        self.env, self.depth = env, depth

    def eval(self, text):
        text = re.sub(r'/\*.*?\*/|//.*', '', text, flags=re.S).strip()
        if not text:
            return 1
        if TOKEN.sub('', text).strip():
            raise ValueError('unsupported syntax: ' + text[:60])
        self.t, self.i = TOKEN.findall(text), 0
        v = self.ternary()
        if self.i != len(self.t):
            raise ValueError('trailing tokens: ' + text[:60])
        return v

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self):
        x = self.peek()
        self.i += 1
        return x

    def ternary(self):
        c = self.binary(0)
        if self.peek() == '?':
            self.take()
            a = self.ternary()
            if self.take() != ':':
                raise ValueError('expected :')
            b = self.ternary()
            return a if c else b
        return c

    def binary(self, lvl):
        if lvl == len(LEVELS):
            return self.unary()
        v = self.binary(lvl + 1)
        while self.peek() in LEVELS[lvl]:
            op = self.take()
            v = OPS[op](v, self.binary(lvl + 1))
        return v

    def unary(self):
        t = self.take()
        if t is None:
            raise ValueError('unexpected end')
        if t == '!':
            return int(not self.unary())
        if t == '-':
            return -self.unary()
        if t == '+':
            return self.unary()
        if t == '~':
            return ~int(self.unary())
        if t == '(':
            v = self.ternary()
            if self.take() != ')':
                raise ValueError('expected )')
            return v
        if t[0].isdigit():
            s = t.rstrip('uUlLfF') if not t.lower().startswith('0x') else t
            return float(s) if '.' in s else int(s, 0)
        if t == 'defined':
            paren = self.peek() == '('
            if paren:
                self.take()
            n = self.take()
            if paren:
                self.take()
            return int(n in self.env.defs or n in self.env.fmacros)
        if self.peek() == '(' and t not in self.env.defs:
            raise ValueError('function-like macro in expression: ' + t)
        if t in self.env.defs:
            if self.depth > 25:
                raise ValueError('macro recursion: ' + t)
            return Ev(self.env, self.depth + 1).eval(self.env.defs[t])
        self.env.unresolved.add(t)
        return 0


def strip_comment(s):
    return re.sub(r'/\*.*?\*/', '', STR.sub(lambda m: m.group(0), s)).split('//')[0] if '//' in s and '"' not in s else s


def preprocess(lines, env, fname):
    out, stack, i = [], [], 0

    def cur():
        return stack[-1][2] if stack else True

    def cond(expr):
        try:
            return bool(Ev(env).eval(expr))
        except Exception as ex:
            env.cond_errors.append({'file': fname, 'line': i + 1, 'expr': expr[:80], 'error': str(ex)})
            return False

    while i < len(lines):
        line = lines[i]
        m = DIRECTIVE.match(line)
        if not m:
            out.append(line if cur() else '')
            i += 1
            continue
        d, rest = m.group(1), m.group(2)
        n = 1
        if d in ('if', 'ifdef', 'ifndef'):
            par = cur()
            if not par:
                v = False
            elif d == 'if':
                v = cond(rest)
            else:
                name = rest.split()[0] if rest.split() else ''
                v = (name in env.defs or name in env.fmacros) == (d == 'ifdef')
            stack.append([par, v, par and v])
        elif d == 'elif' and stack:
            par, taken, _ = stack[-1]
            v = (not taken) and par and cond(rest)
            stack[-1] = [par, taken or v, v]
        elif d == 'else' and stack:
            par, taken, _ = stack[-1]
            stack[-1] = [par, True, par and not taken]
        elif d == 'endif' and stack:
            stack.pop()
        elif d in ('define', 'undef') and cur():
            body = [rest]
            while body[-1].rstrip().endswith('\\') and i + n < len(lines):
                body[-1] = body[-1].rstrip()[:-1]
                body.append(lines[i + n])
                n += 1
            if d == 'undef':
                env.defs.pop(rest.strip(), None)
                env.fmacros.pop(rest.strip(), None)
            else:
                text = '\n'.join(re.sub(r'(?<!:)//.*', '', b) for b in body)
                dm = DEFINE.match(text.strip())
                if dm:
                    name = dm.group(1)
                    if dm.group(2) is not None:
                        env.fmacros[name] = ([p.strip() for p in dm.group(3).split(',') if p.strip()], dm.group(4))
                        env.defs.pop(name, None)
                    else:
                        env.defs[name] = dm.group(4).strip()
                        env.fmacros.pop(name, None)
                    env.src[name] = (fname, i + 1, i + n)
        out.extend([''] * n)
        i += n
    return out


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


def split_top(s):
    out, depth, cur = [], 0, ''
    for c in s:
        if c in '({':
            depth += 1
        elif c in ')}':
            depth -= 1
        if c == ',' and depth == 0:
            out.append(cur.strip())
            cur = ''
        else:
            cur += c
    if cur.strip():
        out.append(cur.strip())
    return out


def num(env, expr):
    if expr is None:
        return None
    pf = re.match(r'^PERCENT_FEMALE\(([\d.]+)\)$', expr)
    if pf:
        return min(254, int(float(pf.group(1)) * 255 / 100))
    try:
        v = Ev(env).eval(expr)
        return int(v) if float(v).is_integer() else v
    except Exception:
        return None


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


def parse_block(env, dex, ident, body, gen, fname, start, end):
    stats, stats_raw = {}, {}
    for k in STATS:
        v = first(r'\.' + k + r'\s*=\s*([^,]+),', body)
        n = num(env, v)
        stats[k] = n if isinstance(n, int) else None
        if stats[k] is None and v is not None:
            stats_raw[k] = v
    dexraw = first(r'\.natDexNum\s*=\s*(\w+)', body)
    rec = {
        'id': ident,
        'family_file_generation': gen,
        'name': first(r'\.speciesName\s*=\s*_\("((?:[^"\\]|\\.)*)"\)', body),
        'natDexNum': dexraw,
        'natDexNumber': dex.get(dexraw) if dexraw else None,
        'stats': stats,
        'stats_raw': stats_raw,
        'bst': sum(stats.values()) if all(v is not None for v in stats.values()) else None,
        'types': args(first(r'\.types\s*=\s*MON_TYPES\(([^)]*)\)', body)),
        'abilities': args(first(r'\.abilities\s*=\s*\{([^}]*)\}', body)),
        'catchRate': num(env, first(r'\.catchRate\s*=\s*([^,]+),', body)),
        'genderRatio_raw': first(r'\.genderRatio\s*=\s*([^,]+),', body),
        'genderRatio': num(env, first(r'\.genderRatio\s*=\s*([^,]+),', body)),
        'eggGroups': args(first(r'MON_EGG_GROUPS\(([^)]*)\)', body)),
        'evolutions': parse_evos(body),
        'config_evaluated': True,
        'obtainability': 'requires_manual_review',
        'source': {'file': REL + fname, 'line_start': start, 'line_end': end, 'commit': COMMIT},
        '_body': body,
    }
    miss = [k for k in ('name', 'natDexNum', 'types', 'abilities') if not rec[k]]
    miss += [k for k in STATS if stats[k] is None]
    rec['missing_fields'] = miss
    return rec


def load_env():
    env = Env()
    for g in range(1, 10):
        env.defs['GEN_%d' % g] = str(g)
    env.defs['GEN_LATEST'] = '9'
    scanned = []
    pat = re.compile(r'^\s*#\s*define\s+(GEN_(?:\d+|LATEST))\s+([^/\n]+)')
    for p in sorted((UP / 'include').rglob('*.h')) if (UP / 'include').exists() else []:
        if 'constants' in p.parts or 'config' in p.parts:
            for ln in p.read_text(encoding='utf-8', errors='replace').splitlines():
                m = pat.match(ln)
                if m:
                    env.defs[m.group(1)] = m.group(2).strip()
                    scanned.append(str(p.relative_to(UP)))
    cfg = []
    cdir = UP / 'include' / 'config'
    if cdir.exists():
        for p in sorted(cdir.glob('*.h')):
            if p.name == 'test.h':
                continue
            preprocess(p.read_text(encoding='utf-8', errors='replace').splitlines(), env, 'include/config/' + p.name)
            cfg.append(p.name)
    return env, cfg


def load_dex(env):
    dex = {}
    p = UP / 'include' / 'constants' / 'pokedex.h'
    if not p.exists():
        return dex
    lines = preprocess(p.read_text(encoding='utf-8', errors='replace').splitlines(), env, 'include/constants/pokedex.h')
    n = 0
    for ln in lines:
        m = re.match(r'^\s*(NATIONAL_DEX_\w+)\s*(?:=\s*(\w+))?\s*,?\s*(?://.*)?$', ln)
        if not m:
            continue
        if m.group(2):
            v = m.group(2)
            n = int(v) if v.isdigit() else dex.get(v, n)
        dex[m.group(1)] = n
        n += 1
    return dex


def main():
    env, cfg = load_env()
    dex = load_dex(env)
    files = sorted(FAM.glob('gen_*_families.h'))
    active = {f: preprocess(f.read_text(encoding='utf-8', errors='replace').splitlines(), env, REL + f.name) for f in files}
    species, problems = [], []
    for f in files:
        gen = int(re.search(r'gen_(\d+)', f.name).group(1))
        lines = active[f]
        i = 0
        while i < len(lines):
            m = START.match(lines[i])
            if m:
                end = block_end(lines, i)
                if end < 0:
                    problems.append({'file': REL + f.name, 'line': i + 1, 'id': m.group(1), 'error': 'unbalanced braces'})
                    i += 1
                    continue
                try:
                    species.append(parse_block(env, dex, m.group(1), '\n'.join(lines[i:end + 1]), gen, f.name, i + 1, end + 1))
                except Exception as ex:
                    problems.append({'file': REL + f.name, 'line': i + 1, 'id': m.group(1), 'error': repr(ex)})
                i = end + 1
                continue
            m = CALL.match(lines[i])
            if m and m.group(2) in env.fmacros:
                params, mbody = env.fmacros[m.group(2)]
                a = split_top(m.group(3))
                if len(a) != len(params):
                    problems.append({'file': REL + f.name, 'line': i + 1, 'id': m.group(1), 'error': 'macro %s expects %d args, got %d' % (m.group(2), len(params), len(a))})
                else:
                    mp = dict(zip(params, a))
                    body = re.sub(r'\b(\w+)\b', lambda x: mp.get(x.group(1), x.group(0)), mbody).replace('##', '')
                    sf, ls, le = env.src.get(m.group(2), (REL + f.name, i + 1, i + 1))
                    try:
                        rec = parse_block(env, dex, m.group(1), body, gen, f.name, i + 1, i + 1)
                        rec['alias'] = {'macro': m.group(2), 'defined_at': {'file': sf, 'line_start': ls, 'line_end': le}}
                        species.append(rec)
                    except Exception as ex:
                        problems.append({'file': REL + f.name, 'line': i + 1, 'id': m.group(1), 'error': repr(ex)})
                i += 1
                continue
            m = ALIAS.match(lines[i])
            if m:
                name = m.group(2)
                if name in env.defs and ('.baseHP' in env.defs[name] or '{' in env.defs[name]):
                    sf, ls, le = env.src.get(name, (REL + f.name, i + 1, i + 1))
                    try:
                        rec = parse_block(env, dex, m.group(1), env.defs[name], gen, f.name, i + 1, i + 1)
                        rec['alias'] = {'macro': name, 'defined_at': {'file': sf, 'line_start': ls, 'line_end': le}}
                        species.append(rec)
                    except Exception as ex:
                        problems.append({'file': REL + f.name, 'line': i + 1, 'id': m.group(1), 'error': repr(ex)})
                else:
                    problems.append({'file': REL + f.name, 'line': i + 1, 'id': m.group(1), 'error': 'alias target is not a known species macro: ' + name})
            i += 1
    examples = [{'id': s['id'], 'missing': s['missing_fields'], 'source': s['source'], 'snippet': s['_body'].splitlines()[:45]}
                for s in species if s['missing_fields']][:4]
    for s in species:
        s.pop('_body', None)
    out = root / 'public' / 'data'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'pokemon.json').write_text(json.dumps({'upstream_commit': COMMIT, 'count': len(species), 'species': species}, indent=1))
    (out / 'extraction_problems.json').write_text(json.dumps(problems, indent=1))
    (out / 'missing_examples.json').write_text(json.dumps(examples, indent=1))
    (out / 'extraction_meta.json').write_text(json.dumps({
        'config_files_evaluated': cfg, 'defines': len(env.defs), 'function_macros': len(env.fmacros),
        'dex_constants_resolved': len(dex), 'unresolved_identifiers': sorted(env.unresolved)[:200],
        'condition_errors': env.cond_errors[:50], 'condition_error_count': len(env.cond_errors)}, indent=1))
    print('species', len(species), 'problems', len(problems), 'unresolved', len(env.unresolved), 'cond_errors', len(env.cond_errors))


if __name__ == '__main__':
    main()
