import { useMemo, useState } from 'react';
import { useJson } from '../site/data';
import { useLegends } from './LegendaryPages';
import type { AbilityRow, FormRef, IndexRow } from '../site/types';
import { ACQ_LABEL, Async, Crumbs, Field, Pager, REGIONS, Sel, TypeBadges, setQuery } from '../site/ui';
type F = { q: string; type: string; region: string; sort: string };
type DisplayRow = {
  base: IndexRow;
  form: FormRef | null;
  dn: string;
  t: string[];
  bst: number;
  ab: string[];
  ha: string[];
  r: string[];
  a: string[];
  href: string;
};
const SIZE = 50;
const norm = (s: string): string =>
  s
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ')
    .trim()
    .replace(/\s+/g, ' ');
const tokens = (s: string): string[] => norm(s).split(' ').filter(Boolean);
function aliasMatches(query: string, aliases: string[]): boolean {
  const q = norm(query);
  if (!q) return false;
  const qt = tokens(q);
  return aliases.some((alias) => {
    const a = norm(alias);
    if (!a) return false;
    if (a === q || a.startsWith(q) || a.includes(q)) return true;
    const at = tokens(a);
    return qt.every((t) => at.some((x) => x.startsWith(t)));
  });
}
function mainForm(r: IndexRow): FormRef {
  return (
    (r.forms ?? []).find((f) => f.k === r.k) ?? {
      k: r.k,
      label: 'Regular',
      dn: r.dn,
      note: null,
      t: r.t,
      bst: r.bst,
      ab: r.ab,
      ha: r.ha,
      r: r.r,
      a: r.a,
      aliases: [r.dn, r.n],
    }
  );
}
function displayRow(base: IndexRow, form: FormRef | null): DisplayRow {
  if (!form || form.k === base.k) {
    return { base, form: null, dn: base.dn, t: base.t, bst: base.bst, ab: base.ab, ha: base.ha, r: base.r, a: base.a, href: '#/pokedex/' + base.k };
  }
  return {
    base,
    form,
    dn: form.dn,
    t: form.t ?? base.t,
    bst: form.bst ?? base.bst,
    ab: form.ab ?? [],
    ha: form.ha ?? [],
    r: form.r ?? [],
    a: form.a ?? [],
    href: '#/pokedex/' + base.k + '?form=' + encodeURIComponent(form.k),
  };
}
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
  const special = useMemo(() => new Set(legends.status === 'ready' ? legends.data.encounters.map((e) => e.species) : []), [legends]);
  const types = useMemo(() => Array.from(new Set(rows.flatMap((r) => (r.forms ?? []).flatMap((x) => x.t ?? []).concat(r.t, r.xt ?? [])))).sort(), [rows]);
  const list = useMemo(() => {
    const q = norm(f.q);
    const out: DisplayRow[] = [];
    for (const r of rows) {
      const forms = r.forms ?? [mainForm(r)];
      const baseTokens = new Set(tokens(r.n + ' ' + r.dn));
      const queryTokens = tokens(q);
      const exactBase = !!q && (q === norm(r.n) || q === norm(r.dn) || String(r.num) === q);
      const hasQualifier = queryTokens.some((t) => !baseTokens.has(t) && !/^\d+$/.test(t));
      const mainMatches =
        !q ||
        exactBase ||
        norm(r.dn).includes(q) ||
        norm(r.n).includes(q) ||
        norm(r.k).includes(q) ||
        String(r.num) === q;
      const formMatches = forms.filter((form) => form.k !== r.k && aliasMatches(q, form.aliases ?? [form.dn, form.label + ' ' + r.n, r.n + ' ' + form.label]));
      let candidates: DisplayRow[] = [];
      if (!q) {
        const main = displayRow(r, null);
        if ((!f.type || main.t.includes(f.type)) && (!f.region || main.r.includes(f.region))) candidates = [main];
        else {
          candidates = forms
            .filter((form) => form.k !== r.k)
            .map((form) => displayRow(r, form))
            .filter((x) => (!f.type || x.t.includes(f.type)) && (!f.region || x.r.includes(f.region)));
        }
      } else if (exactBase || !hasQualifier) {
        if (mainMatches) candidates = [displayRow(r, null)];
      } else if (formMatches.length > 0) {
        candidates = formMatches.map((form) => displayRow(r, form));
      } else if (mainMatches) {
        candidates = [displayRow(r, null)];
      }
      for (const x of candidates) {
        if (f.type && !x.t.includes(f.type)) continue;
        if (f.region && !x.r.includes(f.region)) continue;
        out.push(x);
      }
    }
    out.sort((a, b) => {
      if (f.sort === 'name') return a.dn.localeCompare(b.dn) || a.base.num - b.base.num || a.href.localeCompare(b.href);
      if (f.sort === 'bst') return b.bst - a.bst || a.base.num - b.base.num || a.dn.localeCompare(b.dn);
      return (a.base.num || 1e9) - (b.base.num || 1e9) || Number(!!a.form) - Number(!!b.form) || a.dn.localeCompare(b.dn);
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
  const formResults = list.filter((x) => x.form).length;
  return (
    <>
      <p className="note">
        Search by species or form, for example “Alolan Raichu”, “Galarian Meowth”, “Rotom Wash” or “Fire Arceus”. Form results open the species page with that form selected. “Not documented yet” means how to obtain it has not been written up, not that it cannot be obtained.
      </p>
      <div className="filters">
        <Field label="Search" value={f.q} onChange={(v) => change({ q: v })} placeholder="Name, form or Dex number" />
        <Sel label="Type" value={f.type} onChange={(v) => change({ type: v })} options={types.map((t): [string, string] => [t, t])} all="All types" />
        <Sel label="Region" value={f.region} onChange={(v) => change({ region: v })} options={REGIONS.map((r): [string, string] => [r, r])} all="Any region" />
        <Sel label="Sort by" value={f.sort} onChange={(v) => change({ sort: v || 'num' })} all="National Dex number" options={[['name', 'Name'], ['bst', 'Base stat total']]} />
      </div>
      <p role="status">
        {list.length} {formResults ? 'results' : 'Pokédex entries'}
        {formResults ? ' · ' + formResults + ' form ' + (formResults === 1 ? 'result' : 'results') : ''}
      </p>
      <div className="table-wrap">
        <table className="data-table pokedex-table">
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
            {list.slice((cur - 1) * SIZE, cur * SIZE).map((x) => {
              const r = x.base;
              const key = x.form?.k ?? r.k;
              const acq = x.a.map((a) => ACQ_LABEL[a] ?? a).concat(special.has(key) ? ['Legendary or static encounter'] : []);
              return (
                <tr key={key}>
                  <td>{r.num ? String(r.num).padStart(3, '0') : '—'}</td>
                  <td>
                    <a href={x.href}>{x.dn}</a>
                    {x.form ? (
                      <div className="muted">
                        {r.n} · {x.form.label} form
                      </div>
                    ) : (r.forms?.length ?? 1) > 1 ? (
                      <div className="muted">{r.forms?.length} forms</div>
                    ) : null}
                  </td>
                  <td>
                    <TypeBadges types={x.t} />
                  </td>
                  <td>{x.bst}</td>
                  <td>
                    {x.ab.map((a) => abilities[a]?.n ?? '…').join(', ') || '—'}
                    {x.ha.length > 0 ? <div className="muted">Hidden: {x.ha.map((a) => abilities[a]?.n ?? '…').join(', ')}</div> : null}
                  </td>
                  <td>{x.r.length ? x.r.join(', ') : '—'}</td>
                  <td>{acq.length ? acq.join(', ') : 'Not documented yet'}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <Pager page={cur} pages={pages} onPage={setPage} />
    </>
  );
}
