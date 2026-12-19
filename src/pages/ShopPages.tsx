import { useMemo, useState } from 'react';
import { useJson } from '../site/data';
import type { ItemRow, MoveRow, Shop, ShopItem, ShopList } from '../site/types';
import { Async, Crumbs, Field, REGIONS, setQuery } from '../site/ui';
import { cost } from './ItemPages';
function ItemCell({ e, items, moves }: { e: ShopItem; items: Record<string, string>; moves: Record<string, MoveRow> }) {
if (e.tm) return <a href={'#/tms-and-hms?q=' + e.tm}>{e.tm + ' ' + (moves[e.move ?? '']?.n ?? '')}</a>;
return <a href={'#/items/' + e.k}>{items[e.k] ?? '…'}</a>;
}
export function ShopsPage({ query }: { query: URLSearchParams }) {
const d = useJson<ShopList>('shops.json');
const items = useJson<ItemRow[]>('items.json');
const moves = useJson<Record<string, MoveRow>>('moves.json');
return (
<section>
<Crumbs items={[['Home', '#/'], ['Shops']]} />
<h1>Shops</h1>
<Async load={d}>
{(data) => (
<Async load={items}>
{(rs) => <Async load={moves}>{(mv) => <Directory data={data} items={Object.fromEntries(rs.map((r) => [r.k, r.n]))} moves={mv} query={query} />}</Async>}
</Async>
)}
</Async>
</section>
);
}
function Directory({ data, items, moves, query }: { data: ShopList; items: Record<string, string>; moves: Record<string, MoveRow>; query: URLSearchParams }) {
const [region, setRegion] = useState(REGIONS.includes(query.get('region') ?? '') ? (query.get('region') as string) : REGIONS[0]);
const [q, setQ] = useState(query.get('q') ?? '');
const hay = useMemo(() => {
const m = new Map<string, string>();
for (const s of data.shops) {
const names = s.counters.flatMap((c) => c.stages.flatMap((st) => st.items.map((e) => (e.tm ? e.tm + ' ' + (moves[e.move ?? '']?.n ?? '') : items[e.k] ?? ''))));
m.set(s.id, (s.city + ' ' + s.name + ' ' + names.join(' ')).toLowerCase());
}
return m;
}, [data, items, moves]);
const needle = q.trim().toLowerCase();
const inRegion = data.shops.filter((s) => s.region === region);
const list = inRegion.filter((s) => !needle || (hay.get(s.id) ?? '').includes(needle));
const cities = Array.from(new Set(list.map((s) => s.city)));
const pick = (r: string) => {
setRegion(r);
setQuery({ region: r, q });
};
return (
<>
<div className="tabs" role="tablist">
{REGIONS.map((r) => (
<button key={r} type="button" role="tab" aria-selected={r === region} className={r === region ? 'on' : ''} onClick={() => pick(r)}>
{r} ({data.shops.filter((s) => s.region === r).length})
</button>
))}
</div>
<div className="filters">
<Field label="Search" value={q} onChange={(v) => { setQ(v); setQuery({ region, q: v }); }} placeholder="City, shop or item" />
</div>
<p className="muted">Decoration shops are not listed yet.</p>
<p role="status">{list.length} shops</p>
{cities.map((c) => (
<div key={c}>
<h2>{c}</h2>
<ul>
{list.filter((s) => s.city === c).map((s) => (
<li key={s.id}>
<a href={'#/shops/' + s.id}>{s.name}</a>
</li>
))}
</ul>
</div>
))}
</>
);
}
function Inventory({ shop, items, moves }: { shop: Shop; items: Record<string, string>; moves: Record<string, MoveRow> }) {
const floors = Array.from(new Set(shop.counters.map((c) => c.floor)));
return (
<>
{floors.map((fl) => (
<div key={fl || 'main'}>
{fl && <h2>{fl}</h2>}
{shop.counters.filter((c) => c.floor === fl).map((c, ci) => (
<div key={ci}>
{c.label && <h3>{c.label}</h3>}
{c.stages.map((st, si) => (
<div key={si}>
{(st.added || st.req) && <p className="note">{st.added ? 'Added' + (st.req ? ': ' + st.req : ' later') : st.req}</p>}
<div className="table-wrap">
<table>
<thead>
<tr>
<th scope="col">Item</th>
<th scope="col">Price</th>
</tr>
</thead>
<tbody>
{st.items.map((e) => (
<tr key={e.k}>
<td>
<ItemCell e={e} items={items} moves={moves} />
</td>
<td>{e.price !== null ? cost(e.price, e.cur) : '—'}</td>
</tr>
))}
</tbody>
</table>
</div>
</div>
))}
</div>
))}
</div>
))}
</>
);
}
export function ShopPage({ id }: { id: string }) {
const d = useJson<ShopList>('shops.json');
const items = useJson<ItemRow[]>('items.json');
const moves = useJson<Record<string, MoveRow>>('moves.json');
return (
<section>
<Async load={d}>
{(data) => (
<Async load={items}>
{(rs) => (
<Async load={moves}>
{(mv) => {
const shop = data.shops.find((s) => s.id === id);
if (!shop) return <p role="alert">This shop is not listed.</p>;
return (
<>
<Crumbs items={[['Home', '#/'], ['Shops', '#/shops?region=' + encodeURIComponent(shop.region)], [shop.name]]} />
<h1>{shop.name}</h1>
<p className="muted">
{shop.city}
{shop.link ? ' · ' : ''}
{shop.link && <a href={'#/locations/' + shop.link}>Wild Pokémon here</a>}
</p>
<Inventory shop={shop} items={Object.fromEntries(rs.map((r) => [r.k, r.n]))} moves={mv} />
</>
);
}}
</Async>
)}
</Async>
)}
</Async>
</section>
);
}
