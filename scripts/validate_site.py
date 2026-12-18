import collections, json, pathlib, re, sys
root = pathlib.Path(__file__).resolve().parent.parent
site = root / 'public' / 'data' / 'site'
rd = lambda p: json.loads(p.read_text(encoding='utf-8'))
errors, notes = ([], [])
need = lambda c, m: None if c else errors.append(m)
index = rd(site / 'species_index.json')
names = rd(site / 'names.json')
fidx = rd(site / 'form_index.json')
places = rd(site / 'places.json')
map_index = rd(site / 'map_index.json')
info = rd(site / 'index.json')
listed = {r['k'] for r in index}
all_keys = set(names)
details = {k: rd(site / 'species' / (k + '.json')) for k in all_keys}
nums = {k: details[k].get('num') or 0 for k in all_keys}
dex = collections.Counter((nums[r['k']] for r in index if nums[r['k']]))
need(all((c == 1 for c in dex.values())), 'a National Dex number appears more than once in the directory: ' + json.dumps([n for n, c in dex.items() if c > 1][:8]))
all_nums = {n for n in nums.values() if n}
need(set(dex) == all_nums, 'National Dex numbers missing from the directory: ' + json.dumps(sorted(all_nums - set(dex))[:8]))
no_num = [k for k in all_keys if not nums[k]]
need(all((k in listed for k in no_num)), 'a record without a National Dex number is not listed')
need(len(index) == len(all_nums) + len(no_num), 'directory size is not the number of unique Dex numbers plus unnumbered records')
need(len(index) == info['counts']['species'], 'listed entries differ from index.json')
need(len(all_keys) == info['counts']['records'], 'name count differs from the record count')
need(all((r.get('dn') for r in index)), 'an entry has no name')
need(not any((re.search('SPECIES_|MAP_|ABILITY_|MOVE_', v) for v in names.values())), 'a display name contains a raw identifier')
need(not any((re.search('\\(|\\b(Mega|Alolan|Galarian|Hisuian|Paldean|Gigantamax|Primal|Totem)\\b', r['dn']) for r in index)), 'a directory name carries a form suffix')
need(set(fidx) == all_keys - listed, 'form index does not match the records that are not listed')
bad = 0
for r in index:
    d = details[r['k']]
    if r['k'] not in [f['k'] for f in d.get('forms', [])]:
        bad += 1
    for f in d.get('forms', []):
        if f['k'] not in all_keys or not f['label']:
            bad += 1
        elif f['k'] != r['k'] and details[f['k']].get('base') != r['k']:
            bad += 1
need(bad == 0, 'form lists do not match their records: ' + str(bad))
reach = {x['k'] for r in index for x in details[r['k']]['forms']}
need(reach == all_keys, 'records not reachable from a directory entry: ' + str(len(all_keys - reach)))
need(all((nums[k] == nums[v['base']] for k, v in fidx.items() if nums[k])), 'a grouped form has a different Dex number from its entry')
need(any((r.get('g') for r in index)), 'no generation is set')
notes.append('Directory entries: %d, records: %d, forms grouped under an entry: %d, records without a Dex number: %d' % (len(index), len(all_keys), len(fidx), len(no_num)))
notes.append('Largest groups: ' + json.dumps(sorted(((len(details[r['k']]['forms']), r['dn']) for r in index), reverse=True)[:6]))
ch = details.get('SPECIES_CHARIZARD')
if ch:
    labels = [f['label'] for f in ch['forms']]
    notes.append('Charizard forms: ' + json.dumps(labels))
    need({'Regular', 'Mega X', 'Mega Y', 'Gigantamax'} <= set(labels), 'Charizard is missing an expected form: ' + json.dumps(labels))
if 'SPECIES_UNOWN_F' in names:
    need(names['SPECIES_UNOWN_F'] == 'Unown (F)', 'Unown F is named ' + names['SPECIES_UNOWN_F'])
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
tm = rd(site / 'tms.json')
expect = {'TM13': 'ICE_BEAM', 'TM26': 'EARTHQUAKE', 'TM35': 'FLAMETHROWER', 'TM51': 'ROOST', 'TM54': 'FALSE_SWIPE', 'TM70': 'DEFOG', 'TM76': 'STEALTH_ROCK', 'TM93': 'TERA_BLAST', 'HM01': 'CUT', 'HM02': 'FLY', 'HM03': 'SURF', 'HM04': 'STRENGTH', 'HM05': 'FLASH', 'HM06': 'ROCK_SMASH', 'HM07': 'WATERFALL', 'HM08': 'DIVE'}
mvs = rd(site / 'moves.json')
slugs = {p['id'] for p in places['places']}
need(len({r['id'] for r in tm}) == len(tm), 'a TM or HM number appears twice')
need(sum((r['kind'] == 'TM' for r in tm)) == 93, 'the number of TMs is not 93')
need(sum((r['kind'] == 'HM' for r in tm)) == 8, 'the number of HMs is not 8')
for k, mv in expect.items():
    r = next((x for x in tm if x['id'] == k), None)
    need(r is not None and r['move'] == 'MOVE_' + mv, k + ' does not teach ' + mv)
need(all((r['move'] in mvs for r in tm)), 'a TM or HM move is missing from the move list')
need(all((r['pp'] for r in tm)), 'a TM or HM has no PP')
need(all((r['regions'] for r in tm)), 'a TM or HM has no acquisition location')
dupes = bad_links = tech = bad_cost = bad_gym = 0
for r in tm:
    seen_e = set()
    for g in r['regions']:
        for e in g['entries']:
            key = (g['region'], e['place'], e['sub'], e['how'], e['price'], e['coins'], e['note'])
            dupes += key in seen_e
            seen_e.add(key)
            bad_links += bool(e['link']) and e['link'] not in slugs
            tech += bool(re.search('MAP_|ITEM_|SPECIES_|FLAG_|EventScript', e['place'] + e['sub'] + e['note']))
            bad_cost += e['how'] == 'shop' and e['price'] is None or (e['how'] == 'coins' and e['coins'] is None)
            bad_gym += e['note'] == 'Gym Leader reward' and 'Gym' not in e['place']
need(dupes == 0, 'duplicate acquisition records: %d' % dupes)
need(bad_links == 0, 'broken location links in the TM and HM data: %d' % bad_links)
need(tech == 0, 'internal identifiers in TM and HM locations: %d' % tech)
need(bad_cost == 0, 'a shop or Game Corner record has no price: %d' % bad_cost)
need(bad_gym == 0, 'a Gym reward is not in a Gym: %d' % bad_gym)
notes.append('TMs: %d, HMs: %d, acquisition records: %d' % (sum((r['kind'] == 'TM' for r in tm)), sum((r['kind'] == 'HM' for r in tm)), sum((len(g['entries']) for r in tm for g in r['regions']))))
L = ['# Site Validation Report', '', '- Errors: ' + str(len(errors))] + ['- ' + n for n in notes] + ['', '## Errors'] + (['- ' + e for e in errors[:40]] or ['none'])
(root / 'VALIDATE_SITE_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
sys.exit(1 if errors else 0)
