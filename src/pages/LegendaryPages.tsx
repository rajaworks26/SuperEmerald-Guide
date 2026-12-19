import { useMemo, useState } from 'react';
import { useJson } from '../site/data';
import type { IndexRow, ItemRow, LegendData, LegendEnc } from '../site/types';
import { Async, Crumbs, Field, REGIONS, Sel, TypeBadges, setQuery } from '../site/ui';
type Dex = Record<string, IndexRow>;
type Refs = { dex: Dex; itemNames: Record<string, string> };
const TABS: Array<[string, string]> = [['legendary', 'Legendary & Mythical'], ['static', 'Other Static Encounters'], ['roaming', 'Roaming Pokémon']];
const PAIR: Record<string, string> = { SPECIES_LATIAS: 'SPECIES_LATIOS', SPECIES_LATIOS: 'SPECIES_LATIAS' };
const cap = (s: string): string => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
const where = (e: LegendEnc): string => (e.tab === 'roaming' ? 'Roams across ' + e.region : e.place + (e.sub ? ' – ' + cap(e.sub) : ''));
const entry = (dex: Dex, k: string): IndexRow | undefined => dex[k];
export const useLegends = () => useJson<LegendData>('legendaries.json');
function useRefs(): Refs {
const idx = useJson<IndexRow[]>('species_index.json');
const items = useJson<ItemRow[]>('items.json');
const dex: Dex = {};
const itemNames: Record<string, string> = {};
if (idx.status === 'ready') for (const r of idx.data) dex[r.k] = r;
if (items.status === 'ready') for (const r of items.data) itemNames[r.k] = r.n;
return { dex, itemNames };
}
function Details({ e, all, refs }: { e: LegendEnc; all: LegendEnc[]; refs: Refs }) {
const reqs = e.req.gates.map((g) => (g.kind === 'league' ? 'Complete the ' + (g.region ?? '') + ' League.' : g.kind === 'champion' ? 'Become ' + (g.region ?? '') + ' Champion.' : 'Complete the four Sevii trials and report back to Burnet.'));
const plain = /^After (the \w+ League|becoming \w+ Champion)\.$/.test(e.req.text.trim());
const other = e.tab === 'roaming' ? all.find((x) => x.tab !== 'roaming' && x.species === PAIR[e.species] && x.place === 'Southern Island') : undefined;
const showHow = e.req.known && !(plain && reqs.length > 0);
return (
<div style={{ padding: '0.5rem 0 0.25rem' }}>
<p>
<strong>Requirements</strong>
</p>
{reqs.length === 0 && e.req.items.length === 0 ? (
<p className="muted">No unlock requirement has been confirmed for this encounter.</p>
) : (
<ul>
{reqs.map((r) => (
<li key={r}>{r}</li>
))}
{e.req.items.map((i) => (
<li key={i.name}>Required item: {i.key ? <a href={'#/items/' + i.key}>{i.name}</a> : i.name}</li>
))}
</ul>
)}
{showHow && (
<>
<p>
<strong>{e.tab === 'roaming' ? 'How to release it' : 'How to encounter'}</strong>
</p>
<p>{e.req.text}</p>
</>
)}
{other && (
<p>
Alternative encounter: <a href={'#/pokedex/' + other.species}>{entry(refs.dex, other.species)?.dn ?? other.name}</a> waits on Southern Island at level {other.level}
{other.req.items.length > 0 ? ' with the ' : ''}
{other.req.items.map((i, n) => (
<span key={i.name}>
{n > 0 ? ' and ' : ''}
{i.key ? <a href={'#/items/' + i.key}>{i.name}</a> : i.name}
</span>
))}
.
</p>
)}
{e.held.length > 0 && (
<p>
Holds:{' '}
{e.held.map((h, n) => (
<span key={h}>
{n > 0 ? ', ' : ''}
<a href={'#/items/' + h}>{refs.itemNames[h] ?? '…'}</a>
</span>
))}
</p>
)}
</div>
);
}
function Row({ e, all, refs, compact }: { e: LegendEnc; all: LegendEnc[]; refs: Refs; compact?: boolean }) {
const d = entry(refs.dex, e.species);
return (
<details className="card">
<summary style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem 1rem', alignItems: 'baseline', cursor: 'pointer' }}>
{!compact && (
<strong>
{d ? '#' + (d.num || '?') + ' ' : ''}
{d?.dn ?? e.name}
</strong>
)}
{!compact && d && <TypeBadges types={d.t} />}
<span>Level {e.level}</span>
<span>{e.region}</span>
<span>{e.link ? <a href={'#/locations/' + e.link}>{where(e)}</a> : where(e)}</span>
</summary>
<Details e={e} all={all} refs={refs} />
</details>
);
}
export function LegendariesPage({ query }: { query: URLSearchParams }) {
const d = useLegends();
return (
<section>
<Crumbs items={[['Home', '#/'], ['Legendaries']]} />
<h1>{'Legendaries & Static Encounters'}</h1>
<Async load={d}>{(data) => <Browser all={data.encounters} query={query} />}</Async>
</section>
);
}
function Browser({ all, query }: { all: LegendEnc[]; query: URLSearchParams }) {
const refs = useRefs();
const [f, setF] = useState({ q: query.get('q') ?? '', region: query.get('region') ?? '', tab: TABS.some((t) => t[0] === query.get('tab')) ? (query.get('tab') as string) : 'legendary' });
const regions = REGIONS.filter((r) => all.some((e) => e.region === r));
const matched = useMemo(() => {
const q = f.q.trim().toLowerCase();
return all.filter((e) => {
if (f.region && e.region !== f.region) return false;
if (!q) return true;
const name = (entry(refs.dex, e.species)?.dn ?? e.name).toLowerCase();
return name.includes(q) || e.name.toLowerCase().includes(q) || where(e).toLowerCase().includes(q);
});
}, [all, f.q, f.region, refs.dex]);
const counts: Record<string, number> = {};
for (const t of TABS) counts[t[0]] = matched.filter((e) => e.tab === t[0]).length;
const list = matched
.filter((e) => e.tab === f.tab)
.sort((a, b) => (entry(refs.dex, a.species)?.num || 1e9) - (entry(refs.dex, b.species)?.num || 1e9) || a.level - b.level || a.id.localeCompare(b.id));
const change = (p: Partial<typeof f>) => {
const n = { ...f, ...p };
setF(n);
setQuery(n);
};
return (
<>
<div className="tabs" role="tablist">
{TABS.map(([k, label]) => (
<button key={k} type="button" role="tab" aria-selected={k === f.tab} className={k === f.tab ? 'on' : ''} onClick={() => change({ tab: k })}>
{label} ({counts[k]})
</button>
))}
</div>
<div className="filters">
<Field label="Search" value={f.q} onChange={(v) => change({ q: v })} placeholder="Pokémon or location" />
<Sel label="Region" value={f.region} onChange={(v) => change({ region: v })} options={regions.map((r): [string, string] => [r, r])} all="Any region" />
</div>
{list.length === 0 && <p>No encounters match.</p>}
{list.map((e) => (
<Row key={e.id} e={e} all={all} refs={refs} />
))}
</>
);
}
export function SpeciesEncounters({ list, all }: { list: LegendEnc[]; all: LegendEnc[] }) {
const refs = useRefs();
return (
<>
<h2>Legendary and static encounters</h2>
{list.map((e) => (
<Row key={e.id} e={e} all={all} refs={refs} compact />
))}
</>
);
}
export function PlaceEncounters({ id }: { id: string }) {
const d = useLegends();
const refs = useRefs();
if (d.status !== 'ready') return null;
const list = d.data.encounters.filter((e) => e.link === id);
if (list.length === 0) return null;
return (
<section>
<h2>Legendary and static encounters</h2>
{list.map((e) => (
<Row key={e.id} e={e} all={d.data.encounters} refs={refs} />
))}
</section>
);
}
export function ItemEncounters({ k }: { k: string }) {
const d = useLegends();
const refs = useRefs();
if (d.status !== 'ready') return null;
const list = d.data.encounters.filter((e) => e.req.items.some((i) => i.key === k));
if (list.length === 0) return null;
return (
<>
<h2>Used for encounters</h2>
<ul>
{list.map((e) => (
<li key={e.id}>
<a href={'#/pokedex/' + e.species}>{entry(refs.dex, e.species)?.dn ?? e.name}</a> – {where(e)} (level {e.level})
</li>
))}
</ul>
</>
);
}
