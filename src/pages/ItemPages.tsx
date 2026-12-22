import { useMemo, useState } from 'react';
import { useJson } from '../site/data';
import type { HeldData, ItemAcq, ItemDetail, ItemRow, MegaData, Names, PlaceItemsData } from '../site/types';
import { ItemEncounters } from './LegendaryPages';
import { Async, Crumbs, Field, Pager, REGIONS, Sel, SpeciesLink, setQuery } from '../site/ui';
const SIZE = 50;
const CATS = ['Mega Stones', 'Evolution Stones', 'Evolution Items', 'Held Items', 'Key Items', 'Poké Balls', 'Medicine', 'Berries', 'Fossils', 'Z-Crystals', 'Tera Shards', 'Nature Mints', 'Battle Items', 'Vitamins', 'Treasures', 'Other'];
export const money = (n: number): string => n.toLocaleString('en-US');
export const cost = (n: number | null, cur: string): string => (n === null ? '' : n === 0 && cur === '₽' ? 'Free' : cur === '₽' ? '₽' + money(n) : money(n) + ' ' + cur);
export function ItemsPage({ query }: { query: URLSearchParams }) {
const d = useJson<ItemRow[]>('items.json');
return (
<section>
<Crumbs items={[['Home', '#/'], ['Items']]} />
<h1>Items</h1>
<Async load={d}>{(rows) => <ItemTable rows={rows} query={query} />}</Async>
</section>
);
}
function ItemTable({ rows, query }: { rows: ItemRow[]; query: URLSearchParams }) {
const [f, setF] = useState({ q: query.get('q') ?? '', cat: query.get('cat') ?? '', region: query.get('region') ?? '' });
const [page, setPage] = useState(Math.max(1, Number(query.get('page')) || 1));
const mega = useJson<MegaData>(f.cat === 'Mega Stones' ? 'mega.json' : null);
const cats = useMemo(() => CATS.filter((c) => rows.some((r) => r.c === c)), [rows]);
const regions = REGIONS.filter((r) => rows.some((x) => x.r.includes(r)));
const list = useMemo(() => {
const q = f.q.trim().toLowerCase();
return rows.filter((r) => (!q || r.n.toLowerCase().includes(q)) && (!f.cat || r.c === f.cat) && (!f.region || r.r.includes(f.region)));
}, [rows, f]);
const pages = Math.max(1, Math.ceil(list.length / SIZE));
const cur = Math.min(page, pages);
const change = (p: Partial<typeof f>) => {
const n = { ...f, ...p };
setF(n);
setPage(1);
setQuery(n);
};
const go = (p: number) => {
setPage(p);
setQuery({ ...f, page: p > 1 ? String(p) : '' });
};
return (
<>
<div className="filters">
<Field label="Search" value={f.q} onChange={(v) => change({ q: v })} placeholder="Item name" />
<Sel label="Category" value={f.cat} onChange={(v) => change({ cat: v })} options={cats.map((c): [string, string] => [c, c])} all="All categories" />
<Sel label="Region" value={f.region} onChange={(v) => change({ region: v })} options={regions.map((r): [string, string] => [r, r])} all="Any region" />
</div>
{f.cat === 'Mega Stones' && mega.status === 'ready' && mega.data.unlock && <p className="note">{mega.data.unlock}.</p>}
<p role="status">{list.length} items</p>
<div className="table-wrap">
<table className="data-table items-table">
<thead>
<tr>
<th scope="col">Item</th>
<th scope="col">Category</th>
<th scope="col">Description</th>
<th scope="col">Buy</th>
</tr>
</thead>
<tbody>
{list.slice((cur - 1) * SIZE, cur * SIZE).map((r) => (
<tr key={r.k}>
<td>
<a href={'#/items/' + r.k}>{r.n}</a>
</td>
<td>{r.c}</td>
<td>{r.d || '—'}</td>
<td>{r.b !== null ? cost(r.b, '₽') : '—'}</td>
</tr>
))}
</tbody>
</table>
</div>
<Pager page={cur} pages={pages} onPage={go} />
</>
);
}
function method(a: ItemAcq, items: Record<string, string>, names: Names): string {
const who = a.npc ? a.npc + ' – ' : '';
if (a.how === 'pickup') return 'Pickup';
if (a.how === 'hidden') return 'Hidden item';
if (a.how === 'gift') return who + 'Gift' + (a.note ? ' (' + a.note + ')' : '');
if (a.how === 'sale') return 'Sold for ' + cost(a.price ?? null, '₽');
if (a.how === 'berry_tree') return 'Berry tree';
if (a.how === 'event_pokemon') return 'Held by ' + (names[a.species ?? ''] ?? 'a Pokémon') + ' in a scripted encounter';
if (a.how === 'gift_pokemon') return 'Held by the gifted ' + (names[a.species ?? ''] ?? 'Pokémon');
if (a.how === 'exchange') {
const give = a.give ?? [];
const alt = give.some((g) => g.alt);
const parts = give.filter((g) => g.item).map((g) => (g.qty && g.qty > 1 ? g.qty + ' ' : '') + (items[g.item as string] ?? ''));
return 'Exchange ' + parts.join(alt ? ' or ' : ' and ') + (a.note ? ' – ' + a.note : '');
}
return '';
}
type Line = { place: string; link: string | null; text: string; n: number };
function Detail({ it, items, names, boost }: { it: ItemDetail; items: Record<string, string>; names: Names; boost: string }) {
const groups = new Map<string, Map<string, Line>>();
const others = new Map<string, { text: string; rule: string }>();
for (const a of it.acq) {
if (a.how === 'bp' || a.how === 'coins') continue;
if (a.how === 'event_reward') {
others.set((a.source ?? '') + (a.detail ?? ''), { text: (a.source ?? '') + (a.detail ? ' – ' + a.detail : ''), rule: a.rule ?? '' });
continue;
}
const m = method(a, items, names);
if (!m || !a.region) continue;
const g = groups.get(a.region) ?? new Map<string, Line>();
const key = (a.place ?? '') + '|' + (a.sub ?? '') + '|' + m;
const hit = g.get(key);
if (hit) hit.n++;
else g.set(key, { place: a.place ?? '', link: a.link ?? null, text: (a.sub ? ' – ' + a.sub : '') + ' – ' + m, n: 1 });
groups.set(a.region, g);
}
const order = [...REGIONS, ...Array.from(groups.keys()).filter((r) => !REGIONS.includes(r))].filter((r) => groups.has(r));
const held = it.held_by;
const known = order.length > 0 || it.shops.length > 0 || others.size > 0 || held.length > 0;
return (
<>
<Crumbs items={[['Home', '#/'], ['Items', '#/items'], [it.n]]} />
<h1>{it.n}</h1>
<p className="muted">{it.cat}</p>
{it.d && <p>{it.d}</p>}
{(it.buy !== null || it.sell !== null) && (
<dl className="facts">
{it.buy !== null && (
<>
<dt>Buy</dt>
<dd>{cost(it.buy, '₽')}</dd>
</>
)}
{it.sell !== null && (
<>
<dt>Sell</dt>
<dd>{cost(it.sell, '₽')}</dd>
</>
)}
</dl>
)}
<h2>Where to find</h2>
{!known && <p className="muted">Location not yet documented.</p>}
{it.mega_unlock && order.length > 0 && <p className="note">{it.mega_unlock}.</p>}
{order.map((r) => (
<div key={r}>
<h3>{r}</h3>
<ul>
{Array.from((groups.get(r) ?? new Map<string, Line>()).entries()).map(([key, l]) => (
<li key={key}>
{l.link ? <a href={'#/locations/' + l.link}>{l.place}</a> : l.place}
{l.text}
{l.n > 1 ? ' ×' + l.n : ''}
</li>
))}
</ul>
</div>
))}
{it.shops.length > 0 && (
<>
<h2>Shops</h2>
<ul>
{it.shops.map((s, i) => (
<li key={s.id + i}>
<a href={'#/shops/' + s.id}>{s.name}</a>
{s.floor ? ' – ' + s.floor : ''}
{s.counter ? ' – ' + s.counter : ''}
{s.price !== null ? ' – ' + cost(s.price, s.cur) : ''}
{s.req ? ' – ' + s.req : ''}
</li>
))}
</ul>
</>
)}
{others.size > 0 && (
<>
<h2>Other rewards</h2>
<ul>
{Array.from(others.entries()).map(([key, o]) => (
<li key={key}>
{o.text}
{o.rule && <div className="muted">{o.rule}</div>}
</li>
))}
</ul>
</>
)}
<ItemEncounters k={it.k} />
{held.length > 0 && (
<>
<h2>Held by Pokémon</h2>
<ul>
{held.map((h, i) => (
<li key={h.k + i}>
<SpeciesLink k={h.k} names={names} />
{h.event ? ' – holds it in its scripted encounter' : h.gift ? ' – holds it when gifted' : h.pct === null ? '' : ' – ' + h.pct + '%' + (h.boosted !== null && h.boosted !== h.pct ? ' (' + h.boosted + '% with a lead Pokémon that has ' + boost + ')' : '')}
</li>
))}
</ul>
</>
)}
{it.evo.length > 0 && (
<>
<h2>Used to evolve</h2>
<ul>
{it.evo.map((e, i) => (
<li key={e.from + i}>
<SpeciesLink k={e.from} names={names} /> → {e.to ? <SpeciesLink k={e.to} names={names} /> : '…'}
{e.method && e.method !== 'Item' ? ' (' + e.method + ')' : ''}
</li>
))}
</ul>
</>
)}
{it.mega.length > 0 && (
<>
<h2>Mega Evolution</h2>
<ul>
{it.mega.map((m, i) => (
<li key={m.form + i}>
<SpeciesLink k={m.base} names={names} /> → <SpeciesLink k={m.form} names={names} />
</li>
))}
</ul>
</>
)}
</>
);
}
export function ItemPage({ k }: { k: string }) {
const d = useJson<ItemDetail>('items/' + k + '.json');
const rows = useJson<ItemRow[]>('items.json');
const names = useJson<Names>('names.json');
const held = useJson<HeldData>('held.json');
return (
<section>
<Async load={d}>
{(it) => (
<Async load={rows}>
{(rs) => (
<Async load={names}>{(nm) => <Detail it={it} items={Object.fromEntries(rs.map((r) => [r.k, r.n]))} names={nm} boost={held.status === 'ready' ? held.data.boost : 'a boosting ability'} />}</Async>
)}
</Async>
)}
</Async>
</section>
);
}
const HOW: Record<string, string> = { pickup: 'Pickup', hidden: 'Hidden item', gift: 'Gift', berry_tree: 'Berry tree', exchange: 'Exchange', sale: 'Purchase', event_pokemon: 'Held by a scripted Pokémon', gift_pokemon: 'Held by a gifted Pokémon' };
export function PlaceItems({ id }: { id: string }) {
const d = useJson<PlaceItemsData>('item_places.json');
const rows = useJson<ItemRow[]>('items.json');
if (d.status !== 'ready' || rows.status !== 'ready') return null;
const p = d.data[id];
if (!p || (p.items.length === 0 && p.shops.length === 0)) return null;
const names: Record<string, string> = Object.fromEntries(rows.data.map((r) => [r.k, r.n]));
return (
<section>
<h2>Items and shops here</h2>
{p.shops.length > 0 && (
<ul>
{p.shops.map((s) => (
<li key={s.id}>
<a href={'#/shops/' + s.id}>{s.name}</a>
</li>
))}
</ul>
)}
{p.items.length > 0 && (
<ul className="chips">
{p.items.map((e, i) => (
<li key={e.k + e.how + e.sub + i}>
<a href={'#/items/' + e.k}>{names[e.k] ?? '…'}</a>
<span className="muted">
{' – ' + (HOW[e.how] ?? e.how) + (e.sub ? ', ' + e.sub : '') + (e.n > 1 ? ' ×' + e.n : '')}
</span>
</li>
))}
</ul>
)}
</section>
);
}
