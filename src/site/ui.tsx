import type { ReactNode } from 'react';
import { useJson } from './data';
import type { Load } from './data';
export const REGIONS = ['Hoenn', 'Kanto', 'Sevii Islands', 'Johto', 'Sinnoh'];
export const FORM_LABEL: Record<string, string> = { transformation: 'Battle transformation', special: 'Special form', unclassified: 'Extra form', regular: '' };
export const ACQ_LABEL: Record<string, string> = { wild: 'Wild', evolution: 'Evolution', battle_transformation: 'Battle transformation only' };
export const fmt = (v: unknown): string => (v === null || v === undefined ? '' : typeof v === 'object' ? JSON.stringify(v) : String(v));
export const pct = (v: number | null | undefined): string => (v === null || v === undefined ? 'n/a' : String(Math.round(v * 100) / 100) + '%');
export const levels = (a: number, b: number): string => (a === b ? String(a) : a + '–' + b);
export const dash = (n: number): string => (n ? String(n) : '—');
const TIMES = ['Morning', 'Day', 'Evening', 'Night'];
export function todText(list: string[]): string {
const real = Array.from(new Set(list)).filter((x) => x !== 'Default');
if (real.length === 0) return 'Any time of day';
real.sort((a, b) => (TIMES.indexOf(a) < 0 ? 9 : TIMES.indexOf(a)) - (TIMES.indexOf(b) < 0 ? 9 : TIMES.indexOf(b)) || a.localeCompare(b));
return real.join(', ');
}
const TYPE_COLORS: Record<string, [string, string]> = {
Normal: ['#b5b49a', '#20201a'], Fire: ['#f08a3c', '#2b1300'], Water: ['#7aa5f5', '#0a1a3a'], Electric: ['#f6d447', '#2e2500'], Grass: ['#86cc5a', '#11270a'],
Ice: ['#9ddfdc', '#0b2a29'], Fighting: ['#c53a33', '#ffffff'], Poison: ['#b04cae', '#ffffff'], Ground: ['#dcc069', '#2b2200'], Flying: ['#a99bf2', '#1a1440'],
Psychic: ['#f7628f', '#33000f'], Bug: ['#b3c22a', '#212600'], Rock: ['#bfae4a', '#2a2500'], Ghost: ['#7a5fa6', '#ffffff'], Dragon: ['#6b3df5', '#ffffff'],
Dark: ['#6d5646', '#ffffff'], Steel: ['#b9bdd0', '#1a1d2b'], Fairy: ['#e39bc0', '#3a0e26'], Stellar: ['#5fbdb5', '#06201e'],
};
const typeStyle = (t: string) => {
const c = TYPE_COLORS[t] ?? ['#6b7c74', '#ffffff'];
return { background: c[0], color: c[1] };
};
export function Async<T>({ load, children }: { load: Load<T>; children: (d: T) => ReactNode }) {
if (load.status === 'loading') return <p role="status">Loading…</p>;
if (load.status === 'error') return <p role="alert">The data could not be loaded ({load.error}).</p>;
return <>{children(load.data)}</>;
}
const RAW = /^(SPECIES|MOVE|ABILITY)_[A-Z0-9_]+$/;
function Resolved({ id }: { id: string }) {
const prefix = id.split('_')[0];
const path = prefix === 'SPECIES' ? 'names.json' : prefix === 'MOVE' ? 'moves.json' : 'abilities.json';
const d = useJson<Record<string, unknown>>(path);
if (d.status !== 'ready') return <span className="muted">…</span>;
const v = d.data[id];
if (typeof v === 'string') return <>{v}</>;
if (v && typeof v === 'object' && 'n' in v) return <>{String((v as { n: unknown }).n)}</>;
return <>…</>;
}
export function Crumbs({ items }: { items: Array<[string, string?]> }) {
return (
<nav aria-label="Breadcrumb" className="crumbs">
{items.map(([label, href], i) => (
<span key={i}>
{i > 0 && ' / '}
{href ? <a href={href}>{label}</a> : RAW.test(label) ? <Resolved id={label} /> : label}
</span>
))}
</nav>
);
}
export function TypeBadges({ types, base = '#/pokedex?type=' }: { types: string[]; base?: string }) {
return (
<span className="types">
{types.map((t) => (
<a key={t} className="type-badge" style={typeStyle(t)} href={base + encodeURIComponent(t)}>
{t}
</a>
))}
</span>
);
}
export function SpeciesLink({ k, names }: { k: string; names: Record<string, string> }) {
return <a href={'#/pokedex/' + k}>{names[k] ?? '…'}</a>;
}
export function Pager({ page, pages, onPage }: { page: number; pages: number; onPage: (p: number) => void }) {
if (pages <= 1) return null;
return (
<div className="pager">
<button type="button" disabled={page <= 1} onClick={() => onPage(page - 1)}>
Previous
</button>
<span>
Page {page} of {pages}
</span>
<button type="button" disabled={page >= pages} onClick={() => onPage(page + 1)}>
Next
</button>
</div>
);
}
export function Sel({ label, value, onChange, options, all }: { label: string; value: string; onChange: (v: string) => void; options: Array<[string, string]>; all: string }) {
return (
<label>
{label}
<select value={value} onChange={(e) => onChange(e.target.value)}>
<option value="">{all}</option>
{options.map(([v, t]) => (
<option key={v} value={v}>
{t}
</option>
))}
</select>
</label>
);
}
export function Field({ label, value, onChange, placeholder }: { label: string; value: string; onChange: (v: string) => void; placeholder?: string }) {
return (
<label>
{label}
<input type="search" value={value} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
</label>
);
}
export function setQuery(params: Record<string, string>): void {
const path = window.location.hash.split('?')[0] || '#/';
const qs = new URLSearchParams();
for (const [k, v] of Object.entries(params)) {
if (v) qs.set(k, v);
}
const s = qs.toString();
window.history.replaceState(null, '', path + (s ? '?' + s : ''));
}
