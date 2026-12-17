#!/usr/bin/env python3
"""Extract wild encounter tables from upstream src/data/wild_encounters.json.
Slot probabilities are computed from the encounter_rates declared for each field type in the file itself.
Nothing is assumed from vanilla Emerald; structure that does not match is reported, not dropped."""
import json, pathlib, sys, collections

root = pathlib.Path(__file__).resolve().parent.parent
UP = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / '.upstream'
REL = 'src/data/wild_encounters.json'
meta_f = root / 'public/data/meta.json'
COMMIT = json.loads(meta_f.read_text())['upstream_commit'] if meta_f.exists() else 'unknown'
out = root / 'public' / 'data'
out.mkdir(parents=True, exist_ok=True)

data = json.loads((UP / REL).read_text(encoding='utf-8'))
groups = data.get('wild_encounter_groups') if isinstance(data, dict) else None
if not isinstance(groups, list):
    (out / 'encounter_meta.json').write_text(json.dumps({'fatal': 'wild_encounter_groups missing', 'top_level_keys': list(data)[:20] if isinstance(data, dict) else str(type(data))}))
    (out / 'encounters.json').write_text(json.dumps({'upstream_commit': COMMIT, 'records': []}))
    sys.exit('unexpected wild_encounters.json structure')

issues, key_census, extras_census = [], collections.Counter(), collections.Counter()
agg = collections.OrderedDict()
group_info = []
example = None
slot_total = 0

for gi, g in enumerate(groups):
    label = g.get('label')
    fields = {f['type']: f for f in g.get('fields', []) if isinstance(f, dict) and 'type' in f}
    group_info.append({'label': label, 'for_maps': g.get('for_maps'),
                       'fields': [{'type': t, 'rates': f.get('encounter_rates'), 'groups': f.get('groups')} for t, f in fields.items()],
                       'encounters': len(g.get('encounters', []))})
    for ei, enc in enumerate(g.get('encounters', [])):
        if example is None:
            example = json.dumps(enc)[:1800]
        mapid, base = enc.get('map'), enc.get('base_label')
        entry_extras = {}
        for k, v in enc.items():
            key_census[k] += 1
            if k in ('map', 'base_label'):
                continue
            if not (isinstance(v, dict) and isinstance(v.get('mons'), list)):
                extras_census[k] += 1
                entry_extras[k] = v
                continue
            f = fields.get(k)
            rates = f.get('encounter_rates') if f else None
            if f is None or not isinstance(rates, list):
                issues.append({'kind': 'no_field_definition', 'map': mapid, 'method': k, 'group': label})
                rates = None
            mons = v['mons']
            if rates is not None and len(mons) != len(rates):
                issues.append({'kind': 'slot_count_mismatch', 'map': mapid, 'base_label': base, 'method': k, 'mons': len(mons), 'rates': len(rates)})
                rates = None
            table_extras = {kk: vv for kk, vv in v.items() if kk not in ('mons', 'encounter_rate')}
            rod_groups = (f or {}).get('groups') or {}
            for i, mon in enumerate(mons):
                slot_total += 1
                rod = None
                members = None
                for rname, idxs in rod_groups.items():
                    if i in idxs:
                        rod, members = rname, idxs
                pct = None
                if rates is not None:
                    denom = sum(rates[j] for j in (members if members is not None else range(len(rates))))
                    pct = (rates[i] / denom * 100) if denom else None
                key = (mapid, base, k, rod, json.dumps(entry_extras, sort_keys=True), json.dumps(table_extras, sort_keys=True), mon.get('species'))
                r = agg.get(key)
                lo, hi = mon.get('min_level'), mon.get('max_level')
                if r is None:
                    agg[key] = {'map': mapid, 'base_label': base, 'group': label, 'method': k, 'rod': rod,
                                'species': mon.get('species'), 'min_level': lo, 'max_level': hi,
                                'percent': pct, 'slots': [i], 'table_encounter_rate': v.get('encounter_rate'),
                                'table_key': [mapid, base, k, rod, json.dumps(entry_extras, sort_keys=True), json.dumps(table_extras, sort_keys=True)],
                                'extras': dict(entry_extras, **table_extras) or None,
                                'source': {'file': REL, 'commit': COMMIT, 'path': 'wild_encounter_groups[%d].encounters[%d].%s.mons[%d]' % (gi, ei, k, i)}}
                else:
                    r['slots'].append(i)
                    if pct is not None and r['percent'] is not None:
                        r['percent'] += pct
                    else:
                        r['percent'] = None
                    r['min_level'] = min(r['min_level'], lo) if None not in (r['min_level'], lo) else None
                    r['max_level'] = max(r['max_level'], hi) if None not in (r['max_level'], hi) else None

records = list(agg.values())
for r in records:
    if r['percent'] is not None:
        r['percent'] = round(r['percent'], 4)
(out / 'encounters.json').write_text(json.dumps({'upstream_commit': COMMIT, 'count': len(records), 'records': records}, separators=(',', ':')))
(out / 'encounter_meta.json').write_text(json.dumps({
    'groups': group_info, 'entry_key_census': dict(key_census), 'non_table_keys': dict(extras_census),
    'issues': issues[:100], 'issue_count': len(issues), 'slot_total': slot_total, 'record_count': len(records),
    'maps': len({r['map'] for r in records}), 'species': len({r['species'] for r in records}), 'example_entry': example}, indent=1))
print('records', len(records), 'slots', slot_total, 'maps', len({r['map'] for r in records}), 'issues', len(issues))
