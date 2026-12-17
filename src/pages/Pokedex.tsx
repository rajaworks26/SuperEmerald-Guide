import { useMemo, useState } from 'react';
import type { ChangeEvent } from 'react';
import type { Dataset, Species } from '../types/data';
import { evoMethod, genderText, pretty, sourceLabel, sourceUrl } from '../utils/format';

const PAGE_SIZE = 50;
const STAT_ROWS: Array<[string, string]> = [
  ['baseHP', 'HP'],
  ['baseAttack', 'Attack'],
  ['baseDefense', 'Defense'],
  ['baseSpAttack', 'Sp. Atk'],
  ['baseSpDefense', 'Sp. Def'],
  ['baseSpeed', 'Speed'],
];

function displayName(s: Species): string {
  return s.name ?? pretty(s.id, 'SPECIES_');
}

function TypeBadges({ types }: { types: string[] }) {
  return (
    <span className="types">
      {types.map((t) => (
        <span key={t} className="type-badge">
          {pretty(t, 'TYPE_')}
        </span>
      ))}
    </span>
  );
}

type SortKey = 'dex' | 'name' | 'bst';

export function PokedexList({ data }: { data: Dataset }) {
  const [query, setQuery] = useState('');
  const [type, setType] = useState('');
  const [gen, setGen] = useState('');
  const [sort, setSort] = useState<SortKey>('dex');
  const [page, setPage] = useState(0);

  const types = useMemo(() => Array.from(new Set(data.species.flatMap((s) => s.types))).sort(), [data]);
  const gens = useMemo(
    () => Array.from(new Set(data.species.map((s) => s.family_file_generation))).sort((a, b) => a - b),
    [data]
  );

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const out = data.species.filter((s) => {
      if (type && !s.types.includes(type)) return false;
      if (gen && String(s.family_file_generation) !== gen) return false;
      if (!q) return true;
      return (
        (s.name ?? '').toLowerCase().includes(q) ||
        s.id.toLowerCase().includes(q) ||
        String(s.natDexNumber ?? '') === q
      );
    });
    out.sort((a, b) => {
      if (sort === 'name') return displayName(a).localeCompare(displayName(b)) || a.id.localeCompare(b.id);
      if (sort === 'bst') return (b.bst ?? 0) - (a.bst ?? 0) || a.id.localeCompare(b.id);
      return (a.natDexNumber ?? 1e9) - (b.natDexNumber ?? 1e9) || a.id.localeCompare(b.id);
    });
    return out;
  }, [data, query, type, gen, sort]);

  const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const current = Math.min(page, pages - 1);
  const visible = rows.slice(current * PAGE_SIZE, (current + 1) * PAGE_SIZE);

  return (
    <section>
      <nav aria-label="Breadcrumb" className="crumbs">
        <a href="#/">Home</a> / <span>Pokédex</span>
      </nav>
      <h1>Pokédex</h1>
      <p className="note">
        {data.count} species and form records extracted from the Super Emerald source. Obtainability has not been
        extracted yet, so no record is marked obtainable.
      </p>
      <div className="filters">
        <label>
          Search
          <input
            type="search"
            value={query}
            placeholder="Name, ID or Dex number"
            onChange={(e: ChangeEvent<HTMLInputElement>) => {
              setQuery(e.target.value);
              setPage(0);
            }}
          />
        </label>
        <label>
          Type
          <select
            value={type}
            onChange={(e: ChangeEvent<HTMLSelectElement>) => {
              setType(e.target.value);
              setPage(0);
            }}
          >
            <option value="">All types</option>
            {types.map((t) => (
              <option key={t} value={t}>
                {pretty(t, 'TYPE_')}
              </option>
            ))}
          </select>
        </label>
        <label>
          Generation
          <select
            value={gen}
            onChange={(e: ChangeEvent<HTMLSelectElement>) => {
              setGen(e.target.value);
              setPage(0);
            }}
          >
            <option value="">All generations</option>
            {gens.map((g) => (
              <option key={g} value={String(g)}>
                Generation {g}
              </option>
            ))}
          </select>
        </label>
        <label>
          Sort by
          <select
            value={sort}
            onChange={(e: ChangeEvent<HTMLSelectElement>) => {
              setSort(e.target.value as SortKey);
              setPage(0);
            }}
          >
            <option value="dex">National Dex number</option>
            <option value="name">Name</option>
            <option value="bst">Base stat total</option>
          </select>
        </label>
      </div>
      <p role="status">{rows.length} matching records</p>
      {rows.length === 0 ? (
        <p>No species match these filters.</p>
      ) : (
        <div className="table-wrap">
          <table>
            <caption className="sr-only">Species and forms</caption>
            <thead>
              <tr>
                <th scope="col">Dex #</th>
                <th scope="col">Name</th>
                <th scope="col">Types</th>
                <th scope="col">BST</th>
                <th scope="col">Gen</th>
              </tr>
            </thead>
            <tbody>
              {visible.map((s) => (
                <tr key={s.id}>
                  <td>{s.natDexNumber ?? '-'}</td>
                  <td>
                    <a href={'#/pokedex/' + s.id}>{displayName(s)}</a>
                    <div className="muted">{s.id}</div>
                  </td>
                  <td>
                    <TypeBadges types={s.types} />
                  </td>
                  <td>{s.bst ?? '-'}</td>
                  <td>{s.family_file_generation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="pager">
        <button type="button" disabled={current === 0} onClick={() => setPage(current - 1)}>
          Previous
        </button>
        <span>
          Page {current + 1} of {pages}
        </span>
        <button type="button" disabled={current >= pages - 1} onClick={() => setPage(current + 1)}>
          Next
        </button>
      </div>
    </section>
  );
}

export function PokedexDetail({ data, id }: { data: Dataset; id: string }) {
  const s = data.species.find((x) => x.id === id);
  if (!s) {
    return (
      <section>
        <nav aria-label="Breadcrumb" className="crumbs">
          <a href="#/">Home</a> / <a href="#/pokedex">Pokédex</a>
        </nav>
        <h1>Species not found</h1>
        <p>No record named {id} exists in this dataset.</p>
      </section>
    );
  }
  const from = data.species.filter((x) => x.evolutions.some((e) => e.target === s.id));
  return (
    <section>
      <nav aria-label="Breadcrumb" className="crumbs">
        <a href="#/">Home</a> / <a href="#/pokedex">Pokédex</a> / <span>{displayName(s)}</span>
      </nav>
      <h1>
        {displayName(s)} <span className="muted">#{s.natDexNumber ?? '?'}</span>
      </h1>
      <p className="muted">{s.id}</p>
      <TypeBadges types={s.types} />

      <h2>Base stats</h2>
      <table className="stats">
        <tbody>
          {STAT_ROWS.map(([key, label]) => {
            const v = s.stats[key];
            return (
              <tr key={key}>
                <th scope="row">{label}</th>
                <td>{v ?? '-'}</td>
                <td className="barcell">
                  <div className="bar">
                    <span style={{ width: Math.min(100, ((v ?? 0) / 255) * 100) + '%' }} />
                  </div>
                </td>
              </tr>
            );
          })}
          <tr>
            <th scope="row">Total</th>
            <td>{s.bst ?? '-'}</td>
            <td />
          </tr>
        </tbody>
      </table>

      <h2>Details</h2>
      <dl className="facts">
        <dt>Abilities</dt>
        <dd>{s.abilities.length ? s.abilities.map((a) => pretty(a, 'ABILITY_')).join(', ') : '-'}</dd>
        <dt>Catch rate</dt>
        <dd>{s.catchRate ?? '-'}</dd>
        <dt>Gender</dt>
        <dd>{genderText(s.genderRatio)}</dd>
        <dt>Egg groups</dt>
        <dd>{s.eggGroups.length ? s.eggGroups.map((g) => pretty(g, 'EGG_GROUP_')).join(', ') : '-'}</dd>
        <dt>Obtainability</dt>
        <dd>Requires manual review. Encounter, gift and trade data has not been extracted yet.</dd>
      </dl>

      <h2>Evolution</h2>
      {from.length > 0 && (
        <p>
          Evolves from:{' '}
          {from.map((x, i) => (
            <span key={x.id}>
              {i > 0 && ', '}
              <a href={'#/pokedex/' + x.id}>{displayName(x)}</a>
            </span>
          ))}
        </p>
      )}
      {s.evolutions.length === 0 ? (
        <p>No evolutions recorded for this entry.</p>
      ) : (
        <ul>
          {s.evolutions.map((e, i) => (
            <li key={i}>
              {evoMethod(e.method)}
              {e.param !== null && e.param !== undefined ? ' (' + (e.param_resolved ?? e.param) + ')' : ''}
              {' to '}
              {e.target ? <a href={'#/pokedex/' + e.target}>{pretty(e.target, 'SPECIES_')}</a> : '-'}
              {e.conditions_raw ? <code className="cond"> {e.conditions_raw}</code> : null}
            </li>
          ))}
        </ul>
      )}

      <h2>Source</h2>
      <p>
        <a href={sourceUrl(s.source)}>{sourceLabel(s.source)}</a> at upstream commit {s.source.commit.slice(0, 7)}.
      </p>
      {s.alias && <p className="muted">Defined through macro {s.alias.macro}.</p>}
    </section>
  );
}
