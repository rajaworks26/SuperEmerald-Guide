#!/usr/bin/env python3
"""Validate public/data/pokemon.json and write DATA_COVERAGE.md. Exits 1 on errors."""
import json, pathlib, sys, collections

root = pathlib.Path(__file__).resolve().parent.parent
data = root / 'public/data'
d = json.loads((data / 'pokemon.json').read_text())
prob = json.loads((data / 'extraction_problems.json').read_text())
examples = json.loads((data / 'missing_examples.json').read_text())
xmeta = json.loads((data / 'extraction_meta.json').read_text())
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
if xmeta['unresolved_identifiers']:
    at = xmeta.get('unresolved_at', {})
    warnings.append(str(len(xmeta['unresolved_identifiers'])) + ' identifiers in #if conditions were undefined (treated as 0): ' + ', '.join(n + ' @ ' + at.get(n, '?') for n in xmeta['unresolved_identifiers'][:15]))
if xmeta['condition_error_count']:
    warnings.append(str(xmeta['condition_error_count']) + ' #if conditions could not be evaluated (treated as false), e.g. ' + '; '.join(c['expr'] + ' [' + c['error'] + ']' for c in xmeta['condition_errors'][:5]))
nodex = [s['id'] for s in sp if s.get('natDexNumber') is None]
if nodex:
    warnings.append(str(len(nodex)) + ' species have no resolved National Dex number, e.g. ' + ', '.join(nodex[:8]))

evos = sum(len(s['evolutions']) for s in sp)
lines = [
    '# Data Coverage',
    '',
    'Upstream commit: `' + d['upstream_commit'] + '`',
    '',
    '- Config headers evaluated: ' + ', '.join(xmeta['config_files_evaluated']),
    '- Species records parsed (preprocessor conditions evaluated): ' + str(len(sp)),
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
    for ex in examples[:5]:
        lines += ['', '### ' + ex['id'] + ' missing: ' + ', '.join(ex['missing']), '', '```c'] + ex['snippet'][:28] + ['```']
(root / 'DATA_COVERAGE.md').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))
sys.exit(1 if errors else 0)
