import json, pathlib, re, sys
root = pathlib.Path(__file__).resolve().parent.parent
UP = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / '.upstream'
site = root / 'public' / 'data' / 'site'
rd = lambda p: json.loads(p.read_text(encoding='utf-8'))
wr = lambda p, o: p.write_text(json.dumps(o, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
moves = rd(site / 'moves.json')
egg_files = sorted(UP.rglob('egg_moves*.h'))
if not egg_files:
    sys.exit('egg move list not found in the upstream checkout; refusing to hide moves without it')
egg = set()
for f in egg_files:
    egg |= set(re.findall(r'MOVE_[A-Z0-9_]+', f.read_text(encoding='utf-8', errors='replace')))
hidden, egg_only, keep = [], [], {}
for k, v in moves.items():
    if v['lu'] + v['tm'] > 0:
        keep[k] = v
        continue
    ln = rd(site / 'moves' / (k + '.json'))
    if ln['lu'] or ln['tm']:
        keep[k] = v
    elif k in egg:
        keep[k] = v
        egg_only.append(k)
    else:
        hidden.append(dict(v, k=k, reason='no level-up learner, no teachable learner and not an egg move'))
species_moves = set()
for p in (site / 'species').glob('*.json'):
    d = rd(p)
    species_moves |= {m for _, m in d['lu']} | set(d['tm'])
missing = sorted(species_moves - set(keep))
if missing:
    sys.exit('moves used by a Pokemon would be hidden: ' + json.dumps(missing[:10]))
wr(site / 'moves_all.json', moves)
wr(site / 'moves_hidden.json', hidden)
wr(site / 'moves.json', keep)
info = rd(site / 'index.json')
info['counts']['moves'] = len(keep)
info['counts']['moves_hidden'] = len(hidden)
wr(site / 'index.json', info)
L = ['# Move Learnability Audit', '', '- Moves in the creator database: ' + str(len(moves)), '- Moves shown (level-up learner, teachable learner or egg move): ' + str(len(keep)), '- Moves hidden from the player-facing list: ' + str(len(hidden)), '- Moves kept only because they are egg moves: ' + str(len(egg_only)), '- Egg move source files: ' + ', '.join(str(f.relative_to(UP)) for f in egg_files), '', '## Hidden moves']
L += ['- ' + h['n'] + ' (' + h['t'] + ', ' + h['c'] + ')' for h in sorted(hidden, key=lambda x: x['n'])[:150]]
L += ['', '## Egg-move-only moves']
L += ['- ' + moves[k]['n'] for k in sorted(egg_only, key=lambda x: moves[x]['n'])[:60]]
(root / 'MOVES_LEARNABILITY.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L[:8]))
