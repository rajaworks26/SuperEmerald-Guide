# Project Status

Last updated: 2026-12-17

## Upstream
- Repo: https://github.com/LiderMorti00/SuperEmerald (read-only)
- Pinned commit: a52f09f92d88cd5fd10e09964eb51c859eb35b21 (2026-12-17T16:55:49Z)
- Base: pokeemerald-expansion (README says 1.18.0)

## Done
- Inspected upstream layout and existing generators (tools/sfr/se/gen_docs.py, verify_docs_wild.py, gen_obtainable_species.py, gen_tutor_table.py, check_project.py).
- Documented licensing position (see CREDITS.md, DATA_SOURCES.md).

## Not done yet (nothing below is implemented)
- Extraction pipeline (scripts/*.py)
- Vite + React + TypeScript site, base path /SuperEmerald-Guide/
- GitHub Actions: deploy, validate, weekly upstream-update PR
- Datasets, tests, DATA_COVERAGE.md

## Next steps
1. Add scripts/fetch_upstream.py that clones upstream at the pinned commit (run in Actions).
2. Read upstream src/data/pokemon, wild encounter JSON, constants/ and data/maps to design the extractors.
3. Scaffold the Vite app and the deploy workflow.
4. Enable Pages (Settings > Pages > Source: GitHub Actions).
