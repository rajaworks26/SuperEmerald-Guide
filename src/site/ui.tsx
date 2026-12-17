import type { ReactNode } from 'react';
import type { Load } from './data';

export const REGIONS = ['Hoenn', 'Kanto', 'Sevii Islands', 'Johto', 'Sinnoh'];
export const FORM_LABEL: Record<string, string> = { transformation: 'Battle transformation', special: 'Special form', unclassified: 'Extra form', regular: '' };
export const ACQ_LABEL: Record<string, string> = { wild: 'Wild', evolution: 'Evolution', battle_transformation: 'Battle transformation only' };
export const fmt = (v: unknown): string => (v === null || v === undefined ? '' : typeof v === 'object' ? JSON.stringify(v) : String(v));
export const pct = (v: number | null | undefined): string => (v === null || v === undefined ? 'n/a' : String(Math.round(v * 100) / 100) + '%');
export const levels = (a: number, b: number): string => (a === b ? String(a) : a + '–' + b);
export const dash = (n: number): string => (n ? String(n) : '—');

export function Async<T>({ load, children }: { load: Load<T>; children: (d: T) => ReactNode }) {
  if (load.status === 'loading') return <p role="status">Loading…</p>;
  if (load.status === 'error') return <p role="alert">The data could not be loaded ({load.error}).</p>;
  return <>{children(load.data)}</>;
}

export function Crumbs({ items }: { items: Array<[string, string?]> }) {
  return (
    <nav aria-label="Breadcrumb" className="crumbs">
      {items.map(([label, href], i) => (
        <span key={i}>
          {i > 0 && ' / '}
          {href ? <a href={href}>{label}</a> : label}
        </span>
      ))}
    </nav>
  );
}

export function TypeBadges({ types, base = '#/pokedex?type=' }: { types: string[]; base?: string }) {
  return (
    <span className="types">
      {types.map((t) => (
        <a key={t} className="type-badge" href={base + encodeURIComponent(t)}>
          {t}
        </a>
      ))}
    </span>
  );
}

export function SpeciesLink({ k, names }: { k: string; names: Record<string, string> }) {
  return <a href={'#/pokedex/' + k}>{names[k] ?? k}</a>;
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
