import { useMemo, useState } from 'react';
import { useJson } from '../site/data';
import type { MoveRow, TmEntry, TmRow } from '../site/types';
import { Async, Crumbs, Field, REGIONS, Sel, TypeBadges, dash, setQuery } from '../site/ui';
const money = (n: number) => n.toLocaleString('en-US');
function detail(e: TmEntry): string {
const parts: string[] = [];
if (e.price !== null) parts.push('₽' + money(e.price));
if (e.coins !== null) parts.push(money(e.coins) + ' coins');
if (e.how === 'hidden') parts.push('Hidden item');
if (e.npc) parts.push(e.npc + (e.note ? ' (' + e.note + ')' : ''));
else if (e.note) parts.push(e.note);
else if (e.how === 'gift') parts.push('Gift');
return parts.join(' – ');
}
export function Locations({ row }: { row: TmRow }) {
return (
<div>
{row.regions.map((g) => (
<div key={g.region}>
<strong>{g.region}</strong>
<ul style={{ margin: '0.2em 0 0.6em', paddingLeft: '1.1em' }}>
{g.entries.map((e, i) => (
<li key={i}>
{e.link ? <a href={'#/locations/' + e.link}>{e.place}</a> : e.place}
{e.sub ? ' – ' + e.sub : ''}
{detail(e) ? ' – ' + detail(e) : ''}
</li>
))}
</ul>
</div>
))}
</div>
);
}
export function MovePP({ k }: { k: string }) {
const d = useJson<TmRow[]>('tms.json');
if (d.status !== 'ready') return null;
const row = d.data.find((r) => r.move === k);
if (!row || row.pp === null) return null;
return (
<>
<dt>PP</dt>
<dd>{row.pp}</dd>
</>
);
}
export function MoveMachine({ k }: { k: string }) {
const d = useJson<TmRow[]>('tms.json');
if (d.status !== 'ready') return null;
const row = d.data.find((r) => r.move === k);
if (!row) return null;
return (
<>
<h2>{row.id}</h2>
<Locations row={row} />
</>
);
}
export function TmsPage({ query }: { query: URLSearchParams }) {
const tms = useJson<TmRow[]>('tms.json');
const moves = useJson<Record<string, MoveRow>>('moves.json');
return (
<section>
<Crumbs items={[['Home', '#/'], ['TMs and HMs']]} />
<h1>TMs and HMs</h1>
<Async load={tms}>{(rows) => <Async load={moves}>{(m) => <TmTable rows={rows} moves={m} query={query} />}</Async>}</Async>
</section>
);
}
function TmTable({ rows, moves, query }: { rows: TmRow[]; moves: Record<string, MoveRow>; query: URLSearchParams }) {
const q0 = query.get('q') ?? '';
const [f, setF] = useState({ q: q0, type: query.get('type') ?? '', region: query.get('region') ?? '', tab: query.get('tab') ?? (/^hm/i.test(q0) ? 'HM' : 'TM') });
const count = (kind: string) => rows.filter((r) => r.kind === kind).length;
const types = useMemo(() => Array.from(new Set(rows.map((r) => moves[r.move]?.t).filter((t): t is string => !!t))).sort(), [rows, moves]);
const regions = REGIONS.filter((r) => rows.some((x) => x.regions.some((g) => g.region === r)));
const list = useMemo(() => {
const q = f.q.trim().toLowerCase();
const pre = /^(tm|hm)/.exec(q);
const kind = pre ? pre[1].toUpperCase() : f.tab;
const num = q.replace(/^(tm|hm)\s*/, '');
return rows.filter((r) => {
if (r.kind !== kind) return false;
const mv = moves[r.move];
if (q && num !== '' && !(/^\d+$/.test(num) ? r.num === Number(num) : (mv?.n ?? '').toLowerCase().includes(num))) return false;
if (f.type && mv?.t !== f.type) return false;
if (f.region && !r.regions.some((g) => g.region === f.region)) return false;
return true;
});
}, [rows, moves, f]);
const change = (p: Partial<typeof f>) => {
const n = { ...f, ...p };
setF(n);
setQuery(n);
};
return (
<>
<div className="tabs" role="tablist" aria-label="Machines">
{['TM', 'HM'].map((k) => (
<button key={k} type="button" role="tab" aria-selected={f.tab === k} className={f.tab === k ? 'on' : ''} onClick={() => change({ tab: k, q: '' })}>
{k}s ({count(k)})
</button>
))}
</div>
<div className="filters">
<Field label="Search" value={f.q} onChange={(v) => change({ q: v })} placeholder="Number or move name" />
<Sel label="Type" value={f.type} onChange={(v) => change({ type: v })} options={types.map((t): [string, string] => [t, t])} all="All types" />
<Sel label="Region" value={f.region} onChange={(v) => change({ region: v })} options={regions.map((r): [string, string] => [r, r])} all="Any region" />
</div>
<div className="table-wrap">
<table className="data-table tm-table">
<thead>
<tr>
<th scope="col">No.</th>
<th scope="col">Move</th>
<th scope="col">Type</th>
<th scope="col">Category</th>
<th scope="col">Power</th>
<th scope="col">Accuracy</th>
<th scope="col">PP</th>
<th scope="col">Location(s)</th>
</tr>
</thead>
<tbody>
{list.map((r) => {
const mv = moves[r.move];
return (
<tr key={r.id} id={r.id}>
<td>{r.id}</td>
<td>
<a href={'#/moves/' + r.move}>{mv?.n ?? r.move}</a>
</td>
<td>{mv ? <TypeBadges types={[mv.t]} base="#/moves?type=" /> : '—'}</td>
<td>{mv?.c ?? '—'}</td>
<td>{mv ? dash(mv.p) : '—'}</td>
<td>{mv ? dash(mv.a) : '—'}</td>
<td>{r.pp ?? '—'}</td>
<td>
<Locations row={r} />
</td>
</tr>
);
})}
</tbody>
</table>
</div>
</>
);
}
