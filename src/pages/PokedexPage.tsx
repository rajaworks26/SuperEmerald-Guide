import { useMemo, useState } from 'react';
import { useJson } from '../site/data';
import type { AbilityRow, IndexRow } from '../site/types';
import { ACQ_LABEL, Async, Crumbs, FORM_LABEL, Field, Pager, REGIONS, Sel, TypeBadges, setQuery } from '../site/ui';

type F = { q: string; type: string; ability: string; region: string; form: string; acq: string; gen: string; sort: string };
const SIZE = 50;

export default function PokedexPage({ query }: { query: URLSearchParams }) {
  const idx = useJson<IndexRow[]>('species_index.json');
  const abl = useJson<Record<string, AbilityRow>>('abilities.json');
  return (
    <section>
      <Crumbs items={[['Home', '#/'], ['Pokédex']]} />
      <h1>Pokédex</h1>
      <Async load={idx}>{(rows) => <Async load={abl}>{(abilities) => <Table rows={rows} abilities={abilities} query={query} />}</Async>}</Async>
    </section>
  );
}

function Table({ rows, abilities, query }: { rows: IndexRow[]; abilities: Record<string, AbilityRow>; query: URLSearchParams }) {
  const [f, setF] = useState<F>({
    q: query.get('q') ?? '', type: query.get('type') ?? '', ability: query.get('ability') ?? '', region: query.get('region') ?? '',
    form: query.get('form') ?? '', acq: query.get('acq') ?? '', gen: query.get('gen') ?? '', sort: query.get('sort') ?? 'num',
  });
  const [page, setPage] = useState(1);
  const types = useMemo(() => Array.from(new Set(rows.flatMap((r) => r.t))).sort(), [rows]);
  const gens = useMemo(() => Array.from(new Set(rows.map((r) => r.g ?? 0).filter((g) => g > 0))).sort((a, b) => a - b), [rows]);
  const abList = useMemo(() => Object.entries(abilities).sort((a, b) => a[1].n.localeCompare(b[1].n)), [abilities]);
  const list = useMemo(() => {
    const q = f.q.trim().toLowerCase();
    const out = rows.filter((r) => {
      if (q && !(r.n.toLowerCase().includes(q) || r.k.toLowerCase().includes(q) || String(r.num) === q)) return false;
      if (f.type && !r.t.includes(f.type)) return false;
      if (f.ability && !r.ab.includes(f.ability) && !r.ha.includes(f.ability)) return false;
      if (f.region && !r.r.includes(f.region)) return false;
      if (f.gen && String(r.g ?? '') !== f.gen) return false;
      if (f.form === 'official' && r.o !== 1) return false;
      if (f.form === 'extra' && r.o === 1) return false;
      if (['regular', 'transformation', 'special', 'unclassified'].includes(f.form) && r.f !== f.form) return false;
      if (f.acq === 'undocumented' ? r.a.length > 0 : f.acq !== '' && !r.a.includes(f.acq)) return false;
      return true;
    });
    out.sort((a, b) => {
      if (f.sort === 'name') return a.n.localeCompare(b.n) || a.k.localeCompare(b.k);
      if (f.sort === 'bst') return b.bst - a.bst || a.k.localeCompare(b.k);
      return (a.num || 1e9) - (b.num || 1e9) || a.k.localeCompare(b.k);
    });
    return out;
  }, [rows, f]);
  const pages = Math.max(1, Math.ceil(list.length / SIZE));
  const cur = Math.min(page, pages);
  const change = (p: Partial<F>) => {
    const n = { ...f, ...p };
    setF(n);
    setPage(1);
    setQuery(n);
  };
  return (
    <>
      <p className="note">Each Pokémon page lists where it can be found. A blank acquisition means it has not been documented yet, not that it is unobtainable.</p>
      <div className="filters">
        <Field label="Search" value={f.q} onChange={(v) => change({ q: v })} placeholder="Name, ID or Dex number" />
        <Sel label="Type" value={f.type} onChange={(v) => change({ type: v })} options={types.map((t): [string, string] => [t, t])} all="All types" />
        <Sel label="Ability" value={f.ability} onChange={(v) => change({ ability: v })} options={abList.map(([k, a]): [string, string] => [k, a.n])} all="All abilities" />
        <Sel label="Region" value={f.region} onChange={(v) => change({ region: v })} options={REGIONS.map((r): [string, string] => [r, r])} all="Any region" />
        <Sel label="Form" value={f.form} onChange={(v) => change({ form: v })} all="All forms" options={[['official', 'In the creator Pokédex'], ['extra', 'Additional forms'], ['transformation', 'Battle transformations'], ['special', 'Special forms'], ['unclassified', 'Unclassified extra forms']]} />
        <Sel label="Acquisition" value={f.acq} onChange={(v) => change({ acq: v })} all="Any" options={[['wild', 'Wild encounters'], ['evolution', 'Evolution'], ['battle_transformation', 'Battle transformation'], ['undocumented', 'Not documented yet']]} />
        <Sel label="Generation" value={f.gen} onChange={(v) => change({ gen: v })} options={gens.map((g): [string, string] => [String(g), 'Generation ' + g])} all="All generations" />
        <Sel label="Sort by" value={f.sort} onChange={(v) => change({ sort: v || 'num' })} all="National Dex number" options={[['name', 'Name'], ['bst', 'Base stat total']]} />
      </div>
      <p role="status">{list.length} matching records</p>
      <div className="table-wrap">
        <table>
          <caption className="sr-only">Pokémon and forms</caption>
          <thead>
            <tr>
              <th scope="col">#</th>
              <th scope="col">Name</th>
              <th scope="col">Types</th>
              <th scope="col">BST</th>
              <th scope="col">Abilities</th>
              <th scope="col">Regions (wild)</th>
              <th scope="col">Acquisition</th>
            </tr>
          </thead>
          <tbody>
            {list.slice((cur - 1) * SIZE, cur * SIZE).map((r) => (
              <tr key={r.k}>
                <td>{r.num || '—'}</td>
                <td>
                  <a href={'#/pokedex/' + r.k}>{r.n}</a>
                  {FORM_LABEL[r.f] ? <span className="tag">{FORM_LABEL[r.f]}</span> : null}
                  <div className="muted">{r.k}</div>
                </td>
                <td>
                  <TypeBadges types={r.t} />
                </td>
                <td>{r.bst}</td>
                <td>
                  {r.ab.map((a) => abilities[a]?.n ?? a).join(', ')}
                  {r.ha.length > 0 ? <div className="muted">Hidden: {r.ha.map((a) => abilities[a]?.n ?? a).join(', ')}</div> : null}
                </td>
                <td>{r.r.length ? r.r.join(', ') : '—'}</td>
                <td>{r.a.length ? r.a.map((a) => ACQ_LABEL[a] ?? a).join(', ') : 'Not documented yet'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pager page={cur} pages={pages} onPage={setPage} />
    </>
  );
}
