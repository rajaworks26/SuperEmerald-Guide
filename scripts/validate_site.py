import collections, json, pathlib, re, sys
root = pathlib.Path(__file__).resolve().parent.parent
site = root / 'public' / 'data' / 'site'
rd = lambda p: json.loads(p.read_text(encoding='utf-8'))
errors, notes = ([], [])
need = lambda c, m: None if c else errors.append(m)
index = rd(site / 'species_index.json')
names = rd(site / 'names.json')
trans = rd(site / 'transformations.json')
places = rd(site / 'places.json')
map_index = rd(site / 'map_index.json')
info = rd(site / 'index.json')
listed = {r['k'] for r in index}
all_keys = set(names)
need(len(index) == info['counts']['species'], 'listed entries differ from index.json')
need(len(all_keys) == info['counts']['records'], 'name count differs from the record count')
need(all((r.get('dn') for r in index)), 'an entry has no display name')
need(not any((re.search('SPECIES_|MAP_|ABILITY_|MOVE_', v) for v in names.values())), 'a display name contains a raw identifier')
need(not any((k in listed for k, v in trans.items() if v['base'] in listed)), 'a grouped battle transformation is still listed as an entry')
need(all((v['base'] in listed for v in trans.values())), 'a transformation points to a base that is not listed')
need(all((r['f'] != 'transformation' or r['k'] not in trans for r in index)), 'listing contains a grouped transformation')
need(sum((1 for r in index)) + len(trans) == len(all_keys), 'listed entries plus grouped transformations do not add up to all records')
gens = collections.Counter((r.get('g') for r in index))
need(any((g for g in gens)), 'the generation filter has no options')
notes.append('Entries: %d, grouped transformations: %d, records: %d' % (len(index), len(trans), len(all_keys)))
notes.append('Generations: ' + json.dumps({str(k): v for k, v in gens.items()}))
bad = 0
for r in index:
    d = rd(site / 'species' / (r['k'] + '.json'))
    for f in d.get('forms', []):
        if f['k'] not in all_keys or rd(site / 'species' / (f['k'] + '.json')).get('base') != r['k']:
            bad += 1
need(bad == 0, 'forms listed on a base Pokemon do not match their records: ' + str(bad))
ch = site / 'species' / 'SPECIES_CHARIZARD.json'
if ch.exists():
    c = rd(ch)
    labels = [f['dn'] for f in c.get('forms', [])]
    notes.append('Charizard forms: ' + json.dumps(labels))
    need({'Mega Charizard X', 'Mega Charizard Y', 'Gigantamax Charizard'} <= set(labels), 'Charizard is missing an expected form: ' + json.dumps(labels))
for r in places['regions']:
    need(any((p['region'] == r for p in places['places'])), 'no places for region ' + r)
need(not any((re.search('MAP_', p['n']) for p in places['places'])), 'a place name contains a raw map identifier')
orig = set()
for p in (site / 'locations').glob('*.json'):
    m = rd(p)
    for t in m['tables']:
        if t.get('read') and t.get('rows'):
            slug = map_index.get(m['id'])
            need(slug is not None, 'map with wild tables is not part of a place: ' + m['id'])
            for row in t['rows']:
                orig.add((slug, t['method'], t.get('rod'), t['tod'], bool(t.get('post')), t.get('rate'), row['k'], row['min'], row['max'], row['pct'], len(row['slots'])))
new, empty_area = (set(), 0)
for pl in places['places']:
    d = rd(site / 'places' / (pl['id'] + '.json'))
    if not d['areas'] or not d['summary']:
        empty_area += 1
    sp = set()
    for a in d['areas']:
        for t in a['tables']:
            need(len(t['rows']) > 0, 'empty table in place ' + pl['id'])
            for row in t['rows']:
                sp.add(row['k'])
                need(row['k'] in all_keys, 'unknown species in place ' + pl['id'])
                for tod in t['tods']:
                    new.add((pl['id'], t['method'], t['rod'], tod, t['post'], t['rate'], row['k'], row['min'], row['max'], row['pct'], row['slots']))
    need(sp == {s['k'] for s in d['summary']}, 'summary differs from the tables in ' + pl['id'])
need(empty_area == 0, 'places without Pokemon: ' + str(empty_area))
need(orig == new, 'grouped places do not preserve the encounter tables: %d missing, %d extra' % (len(orig - new), len(new - orig)))
notes.append('Places: %d, wild-table maps: %d, encounter rows preserved: %d' % (len(places['places']), len(map_index), len(orig)))
notes.append('Places by region: ' + json.dumps(info['counts'].get('places_by_region')))
L = ['# Site Validation Report', '', '- Errors: ' + str(len(errors))] + ['- ' + n for n in notes] + ['', '## Errors'] + (['- ' + e for e in errors[:40]] or ['none'])
(root / 'VALIDATE_SITE_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
sys.exit(1 if errors else 0)
