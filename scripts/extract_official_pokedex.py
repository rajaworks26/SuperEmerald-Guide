#!/usr/bin/env python3
"""Extract the creator's published Pokedex database (docs/se/pokedex.html) from the pinned upstream checkout.
The page embeds the whole database as `const DATA = {...};`. It is decoded with json.JSONDecoder.raw_decode and
saved unchanged (every field, including the top-level moves and abilities dictionaries) as
public/data/official_pokedex.json. The build id printed in the page is checked against the pinned commit."""
import hashlib, json, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
UP = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / '.upstream'
REL = 'docs/se/pokedex.html'
meta_f = root / 'public/data/meta.json'
COMMIT = json.loads(meta_f.read_text())['upstream_commit'] if meta_f.exists() else 'unknown'
out = root / 'public' / 'data'
out.mkdir(parents=True, exist_ok=True)

raw = (UP / REL).read_bytes()
text = raw.decode('utf-8')
info = {'source_file': REL, 'pinned_commit': COMMIT, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
m = re.search(r'Build\s+([0-9a-f]{7,40})\b', text)
info['build_id'] = m.group(1) if m else None
info['build_matches_pinned'] = bool(m and COMMIT.startswith(m.group(1)))
marker = 'const DATA = '
info['marker_count'] = text.count(marker)
i = text.find(marker)
if i < 0:
    (out / 'official_pokedex_meta.json').write_text(json.dumps(dict(info, fatal='const DATA marker not found'), indent=1))
    sys.exit('const DATA = not found')
start = i + len(marker)
obj, end = json.JSONDecoder().raw_decode(text, start)
info['line_number'] = text.count('\n', 0, i) + 1
info['data_chars'] = end - start
info['char_after_data'] = text[end:end + 1]
info['top_level_keys'] = list(obj.keys()) if isinstance(obj, dict) else str(type(obj))
(out / 'official_pokedex.json').write_text(json.dumps(obj, separators=(',', ':'), ensure_ascii=False), encoding='utf-8')
(out / 'official_pokedex_meta.json').write_text(json.dumps(info, indent=1))
print('official pokedex: build', info['build_id'], 'match', info['build_matches_pinned'], 'line', info['line_number'],
      'species', len(obj.get('species', [])), 'moves', len(obj.get('moves', {})), 'abilities', len(obj.get('abilities', {})))
