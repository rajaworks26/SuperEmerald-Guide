#!/usr/bin/env python3
"""Runs the existing scripts/extract_pokemon.py unchanged, with two targeted corrections applied around it.
1. The game is built with MODERN=1 and TESTING=0 (the upstream Makefile passes -DMODERN=1 -DTESTING=$(TEST) with TEST=0, and the
   creator's gen_docs.py preprocesses with -DMODERN=1 -DTESTING=0 -DEMERALD), so those identifiers are defined instead of left undefined.
2. A conditional such as (P_UPDATED_TYPES >= GEN_6 ? TYPE_FAIRY : TYPE_NORMAL) nested inside MON_TYPES(...) is resolved with the pinned
   configuration instead of keeping both branches (which listed Togepi, Togetic and Togekiss with an extra Normal type)."""
import importlib.util, pathlib, re

here = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('extract_pokemon', here / 'extract_pokemon.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

BUILD_DEFINES = {'MODERN': '1', 'TESTING': '0', 'EMERALD': '1'}
_orig_init = mod.Env.__init__


def _init(self):
    _orig_init(self)
    self.defs.update(BUILD_DEFINES)


mod.Env.__init__ = _init

TERN = re.compile(r'\(\s*([^()?:]+?)\s*\?\s*([^()?:]+?)\s*:\s*([^()?:]+?)\s*\)')


def resolve_inner(env, text):
    for _ in range(20):
        m = TERN.search(text)
        if not m:
            break
        env.track = False
        try:
            cond = mod.Ev(env).eval(m.group(1))
        except Exception:
            break
        finally:
            env.track = True
        text = text[:m.start()] + (m.group(2) if cond else m.group(3)).strip() + text[m.end():]
    return text


_orig_parse = mod.parse_block


def parse_block(env, dex, ident, body, gen, fname, start, end):
    rec = _orig_parse(env, dex, ident, body, gen, fname, start, end)
    tv = mod.resolve(env, mod.field_raw(rec.get('_body') or '', 'types')) or ''
    types = list(dict.fromkeys(re.findall(r'\bTYPE_[A-Z0-9_]+\b', resolve_inner(env, tv))))
    if types and types != rec['types']:
        rec['types_before_correction'] = rec['types']
        rec['types'] = types
    return rec


mod.parse_block = parse_block
mod.main()
