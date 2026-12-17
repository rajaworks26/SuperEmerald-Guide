#!/usr/bin/env python3
"""Cross-reference locations.json with encounters.json and write LOCATION_REPORT.md. Exits 1 on errors."""
import json, pathlib, sys, collections

root = pathlib.Path(__file__).resolve().parent.parent
data = root / 'public/data'
loc = json.loads((data / 'locations.json').read_text(encoding='utf-8'))
enc = json.loads((data / 'encounters.json').read_text(encoding='utf-8'))
locs = loc['locations']
errors, warnings = [], []

for e in loc.get('extraction_errors', []):
    errors.append('extraction: ' + e)
ids = collections.Counter(l['id'] for l in locs)
dup_ids = [i for i, c in ids.items() if c > 1 or i is None]
if dup_ids:
    errors.append('duplicate or missing map ids: ' + ', '.join(str(i) for i in dup_ids[:15]))
if loc.get('duplicate_section_ids'):
    warnings.append('duplicate region map section ids: ' + ', '.join(loc['duplicate_section_ids'][:10]))
by_id = {l['id']: l for l in locs}

enc_maps = sorted({r['map'] for r in enc['records'] if r.get('map')})
unmatched = [m for m in enc_maps if m not in by_id]
matched = [m for m in enc_maps if m in by_id]
if unmatched:
    errors.append(str(len(unmatched)) + ' encounter maps missing from locations: ' + ', '.join(unmatched[:20]))

def with_issue(ids_, key):
    return [m for m in ids_ if key in by_id[m]['issues']]

unnamed = [m for m in matched if not by_id[m]['display_name']]
if unnamed:
    warnings.append(str(len(unnamed)) + ' encounter maps have no display name: ' + ', '.join(m + ' (' + str(by_id[m]['region_map_section']) + ')' for m in unnamed[:20]))
noregion = [m for m in matched if not by_id[m]['region']]
if noregion:
    warnings.append(str(len(noregion)) + ' encounter maps have no verified region: ' + ', '.join(noregion[:20]))
macro = [m for m in matched if by_id[m]['has_text_macro']]
if macro:
    warnings.append(str(len(macro)) + ' encounter maps use a text macro in the display name (kept raw): ' + ', '.join(m + '=' + str(by_id[m]['display_name']) for m in macro[:10]))
nocat = [m for m in matched if not by_id[m]['category']]
if nocat:
    warnings.append(str(len(nocat)) + ' encounter maps have no category: ' + ', '.join(nocat[:10]))

all_unnamed = [l['id'] for l in locs if not l['display_name']]
all_noregion = [l['id'] for l in locs if not l['region']]
names = collections.defaultdict(list)
for l in locs:
    if l['display_name']:
        names[l['display_name']].append(l['id'])
dups = {n: v for n, v in names.items() if len(v) > 1}
enc_set = set(matched)
dups_enc = {n: [i for i in v if i in enc_set] for n, v in dups.items() if sum(1 for i in v if i in enc_set) > 1}

reg = collections.Counter(by_id[m]['region'] or 'UNRESOLVED' for m in matched)
cat = collections.Counter(by_id[m]['category'] or 'UNRESOLVED' for m in matched)
lines = ['# Location Report', '',
         '- Maps in location database: ' + str(len(locs)),
         '- Maps with encounters: ' + str(len(enc_maps)),
         '- Matched: ' + str(len(matched)),
         '- Unmatched: ' + str(len(unmatched)),
         '- Maps without display name (all maps): ' + str(len(all_unnamed)),
         '- Maps without verified region (all maps): ' + str(len(all_noregion)),
         '- Display names shared by more than one map: ' + str(len(dups)),
         '- Display names shared by more than one encounter map: ' + str(len(dups_enc)),
         '- Regions found: ' + ', '.join(k + '=' + v for k, v in loc['regions'].items()),
         '- Encounter maps by region: ' + ', '.join(k + '=' + str(v) for k, v in reg.most_common()),
         '- Encounter maps by category: ' + ', '.join(k + '=' + str(v) for k, v in cat.most_common()),
         '', '## Errors'] + (['- ' + e for e in errors] or ['- none']) + ['', '## Warnings'] + (['- ' + w for w in warnings] or ['- none'])
lines += ['', '## Shared display names (encounter maps, first 25)']
for n, v in list(dups_enc.items())[:25]:
    lines.append('- ' + n + ': ' + ', '.join(v[:8]) + (' ...' if len(v) > 8 else ''))
lines += ['', '## Sample records']
for m in list(dict.fromkeys(matched[:3] + matched[-2:])):
    l = by_id[m]
    lines.append('- ' + m + ' -> ' + str(l['display_name']) + ' | ' + str(l['region']) + ' | ' + str(l['category']) + ' | floor ' + str(l['floor_number']) + ' | ' + str(l['region_map_section']))
(root / 'LOCATION_REPORT.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('\n'.join(lines))
sys.exit(1 if errors else 0)
