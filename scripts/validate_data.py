#!/usr/bin/env python3
"""Validate public/data/pokemon.json and write DATA_COVERAGE.md. Exits 1 on errors."""
import json, pathlib, sys, collections

root = pathlib.Path(__file__).resolve().parent.parent
data = root / 'public/data'
d = json.loads((data / 'pokemon.json').read_text())
prob = json.loads((data / 'extraction_problems.json').read_text())
examples = json.loads((data / 'missing_examples.json').read_text())
sp = d['species']
ids = [s['id'] for s in sp]
idset = set(ids)
errors, warnings = [], []

if not sp:
    errors.append('no species extracted')
dups = [k for k, v in collections.Counter(ids).items() if v > 1]
if dups:
    errors.append('duplicate species ids: ' + ', '.join(dups[:20]))
bad_evo = []
for s in sp:
    for e in s['evolutions']:
        if e.get('target') not in idset:
            bad_evo.append(s['id'] + ' -> ' + str(e.get('target')))
    for k, v in s['stats'].items():
        if v is not None and not (1 <= v <= 255):
            errors.append(s['id'] + ' ' + k + '=' + str(v) + ' out of range')
if bad_evo:
    errors.append(str(len(bad_evo)) + ' evolution targets not found, e.g. ' + '; '.join(bad_evo[:10]))
missing = [s for s in sp if s['missing_fields']]
by_field = collections.Counter(f for s in missing for f in s['missing_fields'])
if missing:
    warnings.append(str(len(missing)) + ' species have missing fields, e.g. ' + ', '.join(s['id'] for s in missing[:10]))
    warnings.append('missing by field: ' + ', '.join(k + '=' + str(v) for k, v in by_field.most_common()))
if prob:
    warnings.append(str(len(prob)) + ' blocks failed to parse, e.g. ' + '; '.join(p['id'] + ': ' + p['error'] for p in prob[:5]))

evos = sum(len(s['evolutions']) for s in sp)
conditional = sum(1 for s in sp if s['preprocessor_conditions'])
lines = [
    '# Data Coverage',
    '',
    'Upstream commit: `' + d['upstream_commit'] + '`',
    '',
    '- Species blocks parsed: ' + str(len(sp)),
    '- Species behind preprocessor conditions (enabled state not evaluated): ' + str(conditional),
    '- Evolution records parsed: ' + str(evos),
    '- Species with missing fields: ' + str(len(missing)),
    '- Blocks that failed to parse: ' + str(len(prob)),
    '- Species with confirmed acquisition method: 0 (encounter, gift and trade extraction not implemented yet)',
    '- Maps, encounters, items, shops, events: not implemented yet',
    '',
    '## Errors',
] + (['- ' + e for e in errors] or ['- none']) + ['', '## Warnings'] + (['- ' + w for w in warnings] or ['- none'])
if examples:
    lines += ['', '## Missing-field examples']
    for ex in examples[:3]:
        lines += ['', '### ' + ex['id'] + ' missing: ' + ', '.join(ex['missing']), '', '```c'] + ex['snippet'][:40] + ['```']
(root / 'DATA_COVERAGE.md').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))
sys.exit(1 if errors else 0)
