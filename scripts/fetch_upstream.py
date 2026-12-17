#!/usr/bin/env python3
"""Clone upstream Super Emerald at the pinned commit (read-only) and write public/data/meta.json.
Run in CI or locally. Does not execute any upstream code."""
import json, subprocess, sys, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
lock = dict(l.strip().split('=', 1) for l in (root / 'upstream.lock').read_text().splitlines() if '=' in l)
dest = root / '.upstream'

if not dest.exists():
    subprocess.run(['git', 'clone', '--filter=blob:none', '--no-checkout', lock['repo'], str(dest)], check=True)
subprocess.run(['git', '-C', str(dest), 'fetch', 'origin', lock['commit']], check=True)
subprocess.run(['git', '-C', str(dest), 'checkout', '--detach', lock['commit']], check=True)
date = subprocess.run(['git', '-C', str(dest), 'show', '-s', '--format=%cI', lock['commit']],
                      check=True, capture_output=True, text=True).stdout.strip()
out = root / 'public' / 'data'
out.mkdir(parents=True, exist_ok=True)
(out / 'meta.json').write_text(json.dumps({'upstream_repo': lock['repo'], 'upstream_commit': lock['commit'], 'upstream_commit_date': date}, indent=2))
print('pinned', lock['commit'], date)
