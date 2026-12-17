import { useEffect, useMemo, useState } from 'react';
import { useJson } from '../site/data';
import type { LocDetail, LocFile, LocRow, LocTable, Names } from '../site/types';
import { Async, Crumbs, Field, Sel, SpeciesLink, levels, pct, setQuery } from '../site/ui';

export function LocationsPage({ query }: { query: URLSearchParams }) {
  const d = useJson<LocFile>('locations.json');
  return (
    <section>
      <Crumbs items={[['Home', '#/'], ['Locations']]} />
      <h1>Locations</h1>
      <Async load={d}>{(x) => <Directory data={x} query={query} />}</Async>
    </section>
  );
}

function Directory({ data, query }: { data: LocFile; query: URLSearchParams }) {
  const tabs = [...data.regions, 'Unassigned'];
  const [region, setRegion] = useState(query.get('region') ?? 'Hoenn');
  const [q, setQ] = useState(query.get('q') ?? '');
  const [cat, setCat] = useState(query.get('cat') ?? '');
  const [onlyEnc, setOnlyEnc] = useState(query.get('enc') === '1');
  const [limit, setLimit] = useState(100);
  useEffect(() => {
    setQuery({ region, q, cat, enc: onlyEnc ? '1' : '' });
  }, [region, q, cat, onlyEnc]);
  const inRegion = useMemo(() => data.locations.filter((l) => (region === 'Unassigned' ? l.region === null : l.region === region)), [data, region]);
  const cats = useMemo(() => Array.from(new Set(inRegion.map((l) => l.cat ?? 'Other'))).sort(), [inRegion]);
  const groups = useMemo(() => {
    const needle = q.trim().toLowerCase();
    const m = new Map<string, LocRow[]>();
    for (const l of inRegion) {
      if (cat && (l.cat ?? 'Other') !== cat) continue;
      if (onlyEnc && l.read === 0) continue;
      if (needle && !((l.n ?? '').toLowerCase().includes(needle) || l.id.toLowerCase().includes(needle))) continue;
      const key = l.n ?? l.id;
      const a = m.get(key);
      if (a) a.push(l);
      else m.set(key, [l]);
    }
    return Array.from(m.entries()).sort((a, b) => a[0].localeCompare(b[0]));
  }, [inRegion, q, cat, onlyEnc]);
  const count = (r: string) => data.locations.filter((l) => (r === 'Unassigned' ? l.region === null : l.region === r)).length;
  return (
    <>
      <p className="note">Regions follow the game&apos;s own region rule. The Sevii Islands are listed separately from Kanto. Maps that share a display name stay separate entries with their own map IDs.</p>
      <div className="tabs" role="tablist">
        {tabs.map((t) => (
          <button key={t} type="button" role="tab" aria-selected={t === region} className={t === region ? 'on' : ''} onClick={() => { setRegion(t); setCat(''); setLimit(100); }}>
            {t} ({count(t)})
          </button>
        ))}
      </div>
      <div className="filters">
        <Field label="Search" value={q} onChange={(v) => { setQ(v); setLimit(100); }} placeholder="Name or map ID" />
        <Sel label="Area type" value={cat} onChange={(v) => { setCat(v); setLimit(100); }} options={cats.map((c): [string, string] => [c, c])} all="All types" />
        <label>
          Wild encounters
          <select value={onlyEnc ? '1' : ''} onChange={(e) => setOnlyEnc(e.target.value === '1')}>
            <option value="">All areas</option>
            <option value="1">Only areas with wild tables</option>
          </select>
        </label>
      </div>
      <p role="status">{groups.length} areas</p>
      <ul className="loclist">
        {groups.slice(0, limit).map(([name, rows]) => (
          <li key={name}>
            <strong>{name}</strong>
            <ul>
              {rows.map((l) => (
                <li key={l.id}>
                  <a href={'#/locations/' + l.id}>{l.floor !== null && l.floor !== undefined && l.floor !== '' ? 'Floor ' + l.floor : 'Main'}</a> <span className="muted">{l.id}{l.cat ? ' · ' + l.cat : ''}{l.read > 0 ? ' · ' + l.read + ' wild tables' : ''}</span>
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ul>
      {groups.length > limit && (
        <button type="button" onClick={() => setLimit(limit + 100)}>
          Show more
        </button>
      )}
    </>
  );
}

function TableCard({ t, names }: { t: LocTable; names: Names }) {
  return (
    <div className="card">
      <h3>
        {t.method} · {t.tod}
        {t.post ? ' · after the Sinnoh League' : ''}
      </h3>
      <p className="muted">Table encounter rate (raw value from the table): {t.rate ?? 'n/a'}. Slot percentages are the chance of each Pokémon once an encounter has started.</p>
      {t.why && <p className="alert">{t.why}</p>}
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th scope="col">Pokémon</th>
              <th scope="col">Levels</th>
              <th scope="col">Slot chance</th>
              <th scope="col">Slots</th>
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
                <td>{r.slots.length}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {t.empty_pct ? <p className="muted">No Pokémon appears in {pct(t.empty_pct)} of the slots (empty slots).</p> : null}
    </div>
  );
}

function Tables({ id, names }: { id: string; names: Names }) {
  const d = useJson<LocDetail>('locations/' + id + '.json');
  return (
    <Async load={d}>
      {(x) => {
        const read = x.tables.filter((t) => t.read);
        const unread = x.tables.filter((t) => !t.read);
        return (
          <>
            {x.region && <p className="muted">Region: {x.region.region ?? 'not resolved'} ({x.region.basis}). map.json says: {x.region.map_json ?? 'not set'}.</p>}
            <h2>Wild encounter tables</h2>
            {read.length === 0 && <p>No tables that the game reads were found for this map.</p>}
            {read.map((t, i) => (
              <TableCard key={i} t={t} names={names} />
            ))}
            {unread.length > 0 && (
              <details>
                <summary>{unread.length} tables in the data that the game does not read (not acquisition locations)</summary>
                {unread.map((t, i) => (
                  <TableCard key={i} t={t} names={names} />
                ))}
              </details>
            )}
          </>
        );
      }}
    </Async>
  );
}

export function LocationPage({ id }: { id: string }) {
  const list = useJson<LocFile>('locations.json');
  const names = useJson<Names>('names.json');
  return (
    <section>
      <Crumbs items={[['Home', '#/'], ['Locations', '#/locations'], [id]]} />
      <Async load={list}>
        {(l) => (
          <Async load={names}>
            {(nm) => {
              const row = l.locations.find((r) => r.id === id);
              if (!row) return <p role="alert">No map with the ID {id} exists in the data.</p>;
              const same = l.locations.filter((r) => r.n === row.n && r.id !== id);
              return (
                <>
                  <h1>{row.n ?? row.id}</h1>
                  <p className="muted">
                    {row.id} · {row.cat ?? 'area'} · {row.region ?? 'region not resolved'}{row.sec ? ' · ' + row.sec : ''}{row.floor !== null && row.floor !== undefined && row.floor !== '' ? ' · floor ' + row.floor : ''}
                  </p>
                  {row.tables > 0 ? <Tables id={id} names={nm} /> : <p>No wild encounter tables are documented for this map.</p>}
                  {same.length > 0 && (
                    <>
                      <h2>Other maps with the same name</h2>
                      <ul>
                        {same.map((r) => (
                          <li key={r.id}>
                            <a href={'#/locations/' + r.id}>{r.id}</a>
                          </li>
                        ))}
                      </ul>
                    </>
                  )}
                </>
              );
            }}
          </Async>
        )}
      </Async>
    </section>
  );
}
