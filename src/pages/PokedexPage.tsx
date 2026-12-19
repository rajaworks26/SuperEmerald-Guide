import { useMemo, useState } from 'react';
import { useJson } from '../site/data';
import { useLegends } from './LegendaryPages';
import type { AbilityRow, IndexRow } from '../site/types';
import { ACQ_LABEL, Async, Crumbs, Field, Pager, REGIONS, Sel, TypeBadges, setQuery } from '../site/ui';
type F = { q: string; type: string; region: string; sort: string };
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
  const [f, setF] = useState<F>({ q: query.get('q') ?? '', type: query.get('type') ?? '', region: query.get('region') ?? '', sort: query.get('sort') ?? 'num' });
  const [page, setPage] = useState(1);
  const legends = useLegends();
  const fidx = useJson<Record<string, { base: string }>>('form_index.json');
  const groupOf = (k: string): string => (fidx.status === 'ready' ? (fidx.data[k]?.base ?? k) : k);
  const special = new Set(legends.status === 'ready' ? legends.data.encounters.map((e) => groupOf(e.species)) : []);
  const types = useMemo(() => Array.from(new Set(rows.flatMap((r) => r.t.concat(r.xt ?? [])))).sort(), [rows]);
  const list = useMemo(() => {
    const q = f.q.trim().toLowerCase();
    const out = rows.filter((r) => {
      if (q && !(r.dn.toLowerCase().includes(q) || r.k.toLowerCase().includes(q) || String(r.num) === q || (r.fm ?? []).some((x) => x.toLowerCase().includes(q)))) return false;
      if (f.type && !r.t.includes(f.type) && !(r.xt ?? []).includes(f.type)) return false;
      if (f.region && !r.r.includes(f.region)) return false;
      return true;
    });
    out.sort((a, b) => {
      if (f.sort === 'name') return a.dn.localeCompare(b.dn) || a.k.localeCompare(b.k);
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
      <p className="note">Select a Pokémon to see its forms, stats, locations and moves. “Not documented yet” means how to obtain it has not been written up, not that it cannot be obtained.</p>
      <div className="filters">
        <Field label="Search" value={f.q} onChange={(v) => change({ q: v })} placeholder="Name or Dex number" />
        <Sel label="Type" value={f.type} onChange={(v) => change({ type: v })} options={types.map((t): [string, string] => [t, t])} all="All types" />
        <Sel label="Region" value={f.region} onChange={(v) => change({ region: v })} options={REGIONS.map((r): [string, string] => [r, r])} all="Any region" />
        <Sel label="Sort by" value={f.sort} onChange={(v) => change({ sort: v || 'num' })} all="National Dex number" options={[['name', 'Name'], ['bst', 'Base stat total']]} />
      </div>
      <p role="status">{list.length} Pokédex entries</p>
      <div className="table-wrap">
        <table>
          <caption className="sr-only">Pokémon</caption>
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
                <td>{r.num ? String(r.num).padStart(3, '0') : '—'}</td>
                <td>
                  <a href={'#/pokedex/' + r.k}>{r.dn}</a>
                </td>
                <td>
                  <TypeBadges types={r.t} />
                </td>
                <td>{r.bst}</td>
                <td>
                  {r.ab.map((a) => abilities[a]?.n ?? '…').join(', ')}
                  {r.ha.length > 0 ? <div className="muted">Hidden: {r.ha.map((a) => abilities[a]?.n ?? '…').join(', ')}</div> : null}
                </td>
                <td>{r.r.length ? r.r.join(', ') : '—'}</td>
                <td>{r.a.length || special.has(r.k) ? r.a.map((a) => ACQ_LABEL[a] ?? a).concat(special.has(r.k) ? ['Legendary or static encounter'] : []).join(', ') : 'Not documented yet'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pager page={cur} pages={pages} onPage={setPage} />
    </>
  );
}
