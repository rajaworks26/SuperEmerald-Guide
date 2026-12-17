#!/usr/bin/env python3
"""Validate public/data/encounters.json against pokemon.json and write ENCOUNTER_REPORT.md. Exits 1 on errors."""
import json, pathlib, sys, collections

root = pathlib.Path(__file__).resolve().parent.parent
data = root / 'public/data'
enc = json.loads((data / 'encounters.json').read_text())
meta = json.loads((data / 'encounter_meta.json').read_text())
sp_ids = {s['id'] for s in json.loads((data / 'pokemon.json').read_text())['species']}
recs = enc['records']
errors, warnings = [], []

if meta.get('fatal'):
    errors.append(meta['fatal'])
if not recs:
    errors.append('no encounter records extracted')
none_recs = [r for r in recs if r['species'] == 'SPECIES_NONE']
bad_species = sorted({r['species'] for r in recs if r['species'] not in sp_ids and r['species'] != 'SPECIES_NONE'})
if bad_species:
    errors.append(str(len(bad_species)) + ' encounter species not in pokemon.json: ' + ', '.join(str(x) for x in bad_species[:15]))
bad_levels = [r for r in recs if r['species'] != 'SPECIES_NONE' and not (isinstance(r['min_level'], int) and isinstance(r['max_level'], int) and 1 <= r['min_level'] <= r['max_level'] <= 100)]
if bad_levels:
    errors.append(str(len(bad_levels)) + ' records with invalid levels, e.g. ' + '; '.join(str(r['location']) + ' ' + str(r['species']) + ' ' + str(r['min_level']) + '-' + str(r['max_level']) for r in bad_levels[:5]))
sums = collections.defaultdict(float)
nopct = 0
for r in recs:
    if r['percent'] is None:
        nopct += 1
    else:
        sums[tuple(r['table_key'])] += r['percent']
bad_sums = [(k, v) for k, v in sums.items() if abs(v - 100) > 0.01]
if bad_sums:
    errors.append(str(len(bad_sums)) + ' tables whose slot percentages do not sum to 100, e.g. ' + '; '.join(str(k[0]) + '/' + str(k[2]) + '=' + str(round(v, 3)) for k, v in bad_sums[:5]))
mism = [i for i in meta['issues'] if i['kind'] == 'slot_count_mismatch']
if mism:
    errors.append(str(meta['issue_count']) + ' structural issues, e.g. ' + json.dumps(mism[:3]))
unr = meta.get('unreachable', [])
if unr:
    warnings.append(str(len(unr)) + ' tables list more Pokemon than the declared slot rates (' + str(meta.get('unreachable_slot_total')) + ' extra slots). wild_encounter.c only picks indices below the declared count, so extra slots are excluded from records. e.g. ' + json.dumps(unr[:3]))
nofield = [i for i in meta['issues'] if i['kind'] == 'no_field_definition']
if nofield:
    warnings.append(str(len(nofield)) + ' tables use a method with no field definition, e.g. ' + json.dumps(nofield[:3]))
if none_recs:
    warnings.append(str(len(none_recs)) + ' records use SPECIES_NONE (wild_encounter.c returns no encounter for these slots), e.g. ' + ', '.join(sorted({str(r['location']) + '/' + r['method'] for r in none_recs})[:8]))
if nopct:
    warnings.append(str(nopct) + ' records have no computable percentage (' + str(sum(1 for r in recs if r['percent'] is None and not r['for_maps'])) + ' in non-map groups such as Battle Pyramid/Pike)')
aliased = sorted({r['species_alias_of'] + '->' + r['species'] for r in recs if r.get('species_alias_of')})
if aliased:
    warnings.append(str(len(aliased)) + ' encounter species names resolved through species.h aliases, e.g. ' + ', '.join(aliased[:6]))
if meta.get('variants'):
    warnings.append('base_label suffix variants: ' + ', '.join(meta['variants'][:20]) + '; time-of-day suffixes parsed: ' + ', '.join(meta.get('time_of_day_labels', [])) + '; PostLeague labels: ' + str(meta.get('post_league_labels')))
if meta['non_table_keys']:
    warnings.append('entry keys that are not encounter tables (possible time/season/flag conditions): ' + json.dumps(meta['non_table_keys']))

methods = collections.Counter(r['method'] for r in recs)
lines = ['# Encounter Report', '',
         '- Encounter records (merged by species per table): ' + str(len(recs)),
         '- Raw slots read: ' + str(meta['slot_total']),
         '- Maps with encounters: ' + str(meta['maps']),
         '- Distinct species: ' + str(meta['species']),
         '- Records by method: ' + ', '.join(k + '=' + str(v) for k, v in methods.most_common()),
         '', '## Groups']
for g in meta['groups']:
    lines.append('- ' + str(g['label']) + ' (for_maps=' + str(g['for_maps']) + ', encounters=' + str(g['encounters']) + ')')
    for f in g['fields']:
        lines.append('  - field ' + str(f['type']) + ' rates=' + json.dumps(f['rates']) + (' groups=' + json.dumps(f['groups']) if f['groups'] else ''))
lines += ['', '## Entry keys seen', '- ' + json.dumps(meta['entry_key_census']), '', '## Errors'] + (['- ' + e for e in errors] or ['- none']) + ['', '## Warnings'] + (['- ' + w for w in warnings] or ['- none'])
lines += ['', '## Example entry', '', '```json', str(meta['example_entry']), '```']
for i in mism[:3]:
    lines += ['', '## Mismatch example: ' + str(i['map']) + ' ' + str(i['base_label']) + ' ' + str(i['method']) + ' (' + str(i['mons']) + ' mons, ' + str(i['rates']) + ' rates)', '', '```json', str(i.get('example', '')), '```']
(root / 'ENCOUNTER_REPORT.md').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))
sys.exit(1 if errors else 0)
