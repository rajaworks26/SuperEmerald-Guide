import { useEffect, useMemo, useState } from 'react';
import { useJson } from '../site/data';
import type { Names, PlaceArea, PlaceFile, PlaceList, PlaceTable } from '../site/types';
import { Async, Crumbs, Field, Sel, SpeciesLink, levels, pct, setQuery, todText } from '../site/ui';
export function LocationsPage({ query }: { query: URLSearchParams }) {
const d = useJson<PlaceList>('places.json');
return (
<section>
<Crumbs items={[['Home', '#/'], ['Locations']]} />
<h1>Locations</h1>
<Async load={d}>{(x) => <Directory data={x} query={query} />}</Async>
</section>
);
}
function Directory({ data, query }: { data: PlaceList; query: URLSearchParams }) {
const [region, setRegion] = useState(data.regions.includes(query.get('region') ?? '') ? (query.get('region') as string) : data.regions[0] ?? '');
const [q, setQ] = useState(query.get('q') ?? '');
const [cat, setCat] = useState(query.get('cat') ?? '');
const [limit, setLimit] = useState(120);
useEffect(() => {
setQuery({ region, q, cat });
}, [region, q, cat]);
const inRegion = useMemo(() => data.places.filter((p) => p.region === region), [data, region]);
const cats = useMemo(() => Array.from(new Set(inRegion.map((p) => p.cat ?? 'Other'))).sort(), [inRegion]);
const list = useMemo(() => {
const needle = q.trim().toLowerCase();
return inRegion.filter((p) => (!cat || (p.cat ?? 'Other') === cat) && (!needle || p.n.toLowerCase().includes(needle)));
}, [inRegion, q, cat]);
const count = (r: string) => data.places.filter((p) => p.region === r).length;
return (
<>
<p className="note">Showing locations with wild Pokémon or a legendary/static encounter. Floors, rooms and connected areas are grouped under one name, and the Sevii Islands are listed separately from Kanto.</p>
<div className="tabs" role="tablist">
{data.regions.map((t) => (
<button key={t} type="button" role="tab" aria-selected={t === region} className={t === region ? 'on' : ''} onClick={() => { setRegion(t); setCat(''); setLimit(120); }}>
{t} ({count(t)})
</button>
))}
</div>
<div className="filters">
<Field label="Search" value={q} onChange={(v) => { setQ(v); setLimit(120); }} placeholder="Location name" />
<Sel label="Area type" value={cat} onChange={(v) => { setCat(v); setLimit(120); }} options={cats.map((c): [string, string] => [c, c])} all="All types" />
</div>
<p role="status">{list.length} locations</p>
<div className="grid places">
{list.slice(0, limit).map((p) => (
<a key={p.id} className="card cardlink" href={'#/locations/' + p.id}>
<strong>{p.n}</strong>
<span className="muted">
{p.sp ? p.sp + ' Pokémon' : 'Special encounter'}
{p.cat ? ' · ' + p.cat : ''}
</span>
</a>
))}
</div>
{list.length > limit && (
<button type="button" onClick={() => setLimit(limit + 120)}>
Show more
</button>
)}
</>
);
}
function TableCard({ t, names }: { t: PlaceTable; names: Names }) {
return (
<div className="card">
<h3>
{t.method} · {todText(t.tods)}
{t.post ? ' · after the Sinnoh League' : ''}
</h3>
<p className="muted">Encounter rate: {t.rate ?? 'n/a'} (the table&apos;s raw game value, not a percentage). Chances apply once an encounter has started.</p>
<div className="table-wrap">
<table className="data-table location-table">
<thead>
<tr>
<th scope="col">Pokémon</th>
<th scope="col">Levels</th>
<th scope="col">Chance</th>
</tr>
</thead>
<tbody>
{t.rows.map((r, i) => (
<tr key={r.k + i}>
<td>
<SpeciesLink k={r.k} names={names} />
</td>
<td>{levels(r.min, r.max)}</td>
<td>{pct(r.pct)}</td>
</tr>
))}
</tbody>
</table>
</div>
</div>
);
}
function Area({ a, names, others }: { a: PlaceArea; names: Names; others: boolean }) {
const many = a.labels.length > 5;
const heading = a.labels.length === 0 ? (others ? 'Other areas' : null) : many ? a.labels.length + ' connected areas' : a.labels.join(' · ');
return (
<div className="area">
{heading && <h2>{heading}</h2>}
{many && (
<details>
<summary>Areas with these exact encounters</summary>
<p>{a.labels.join(', ')}</p>
</details>
)}
{a.tables.map((t, i) => (
<TableCard key={i} t={t} names={names} />
))}
</div>
);
}
export function LocationPage({ id }: { id: string }) {
const isMap = id.startsWith('MAP_');
const idx = useJson<Record<string, string>>(isMap ? 'map_index.json' : null);
const d = useJson<PlaceFile>(isMap ? null : 'places/' + id + '.json');
const names = useJson<Names>('names.json');
useEffect(() => {
if (isMap && idx.status === 'ready' && idx.data[id]) window.location.replace('#/locations/' + idx.data[id]);
}, [isMap, idx, id]);
if (isMap) {
if (idx.status === 'ready' && !idx.data[id]) return <section><Crumbs items={[['Home', '#/'], ['Locations', '#/locations']]} /><p>This area has no wild Pokémon or special encounter listed.</p></section>;
return <p role="status">Loading…</p>;
}
return (
<section>
<Async load={d}>
{(p) => (
<Async load={names}>
{(nm) => (
<>
<Crumbs items={[['Home', '#/'], ['Locations', '#/locations'], [p.n]]} />
<h1>{p.n}</h1>
<p className="muted">
{p.region}
{p.cat ? ' · ' + p.cat : ''}
</p>
<div className="card">
<h2>Pokémon found here ({p.summary.length})</h2>
{p.summary.length === 0 ? <p className="muted">{p.note ?? 'No wild Pokémon are listed here.'}</p> : null}
<ul className="chips">
{p.summary.map((s) => (
<li key={s.k}>
<SpeciesLink k={s.k} names={nm} />
<span className="muted"> {s.m.join(', ')}{s.post_only ? ', after the Sinnoh League' : ''}</span>
</li>
))}
</ul>
</div>
{p.areas.length > 0 && <p className="muted">Chances and levels are listed per encounter table. Chances from different tables are not combined.</p>}
{p.areas.map((a, i) => (
<Area key={i} a={a} names={nm} others={p.areas.length > 1} />
))}
</>
)}
</Async>
)}
</Async>
</section>
);
}
