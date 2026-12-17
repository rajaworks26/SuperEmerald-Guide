#!/usr/bin/env python3
"""Build public/data/locations.json from upstream data/maps/*/map.json, the region map section
definitions (src/data/region_map/region_map_sections.json) and include/constants/regions.h.
Names, regions and categories are copied from those files only. Nothing is inferred from map ID suffixes.
Unresolved values are kept as null and listed in each record's 'issues'."""
import json, pathlib, re, sys, collections

root = pathlib.Path(__file__).resolve().parent.parent
UP = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / '.upstream'
SECTIONS_REL = 'src/data/region_map/region_map_sections.json'
REGIONS_REL = 'include/constants/regions.h'
GROUPS_REL = 'data/maps/map_groups.json'
meta_f = root / 'public/data/meta.json'
COMMIT = json.loads(meta_f.read_text())['upstream_commit'] if meta_f.exists() else 'unknown'
out = root / 'public' / 'data'
out.mkdir(parents=True, exist_ok=True)
errors = []

regions = {}
try:
    txt = (UP / REGIONS_REL).read_text(encoding='utf-8', errors='replace')
    body = re.search(r'enum\s+Region\s*\{(.*?)\}\s*;', txt, re.S).group(1)
    for tok in re.findall(r'\b(REGION_[A-Z0-9_]+)\b', body):
        if tok != 'REGION_NONE':
            regions[tok] = tok[len('REGION_'):].replace('_', ' ').title()
except Exception as e:
    errors.append('regions.h: ' + repr(e))

sections, dup_sections = {}, []
try:
    for s in json.loads((UP / SECTIONS_REL).read_text(encoding='utf-8'))['map_sections']:
        if s['id'] in sections:
            dup_sections.append(s['id'])
        sections[s['id']] = s
except Exception as e:
    errors.append('region_map_sections.json: ' + repr(e))

group_of = {}
try:
    g = json.loads((UP / GROUPS_REL).read_text(encoding='utf-8'))
    for gname in g.get('group_order', []):
        for folder in g.get(gname, []):
            group_of[folder] = gname
except Exception as e:
    errors.append('map_groups.json: ' + repr(e))

locs = []
for p in sorted((UP / 'data' / 'maps').glob('*/map.json')):
    rel = p.relative_to(UP).as_posix()
    try:
        m = json.loads(p.read_text(encoding='utf-8'))
    except Exception as e:
        errors.append(rel + ': ' + repr(e))
        continue
    folder = p.parent.name
    mapsec = m.get('region_map_section')
    sec = sections.get(mapsec) if mapsec else None
    issues = []
    if not mapsec:
        issues.append('no_region_map_section')
    elif sec is None:
        issues.append('section_not_defined')
    elif not sec.get('name'):
        issues.append('section_has_no_name')
    rc = m.get('region')
    if not rc:
        issues.append('region_missing')
    elif rc not in regions:
        issues.append('region_not_resolved')
    mt = m.get('map_type')
    raw = sec.get('name') if sec else None
    locs.append({
        'id': m.get('id'), 'folder': folder, 'map_group': group_of.get(folder),
        'display_name': raw if raw else None,
        'has_text_macro': bool(raw and '{' in raw),
        'region_map_section': mapsec,
        'region_constant': rc, 'region': regions.get(rc),
        'floor_number': m.get('floor_number'), 'subarea': None,
        'category_constant': mt, 'category': mt[len('MAP_TYPE_'):].replace('_', ' ').title() if isinstance(mt, str) and mt.startswith('MAP_TYPE_') else None,
        'show_map_name': m.get('show_map_name'),
        'issues': issues,
        'source': {'map_json': rel, 'sections_file': SECTIONS_REL, 'regions_file': REGIONS_REL, 'commit': COMMIT},
    })

(out / 'locations.json').write_text(json.dumps({
    'upstream_commit': COMMIT, 'count': len(locs), 'regions': regions,
    'extraction_errors': errors, 'duplicate_section_ids': dup_sections, 'locations': locs}, separators=(',', ':'), ensure_ascii=False), encoding='utf-8')
print('locations', len(locs), 'sections', len(sections), 'regions', len(regions), 'errors', len(errors))
