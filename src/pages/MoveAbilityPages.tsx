import { useMemo, useState } from 'react';
import { useJson } from '../site/data';
import type { AbilityRow, MoveLearners, MoveRow, Names } from '../site/types';
import { Async, Crumbs, Field, Pager, Sel, SpeciesLink, TypeBadges, dash, setQuery } from '../site/ui';

const SIZE = 50;

export function MovesPage({ query }: { query: URLSearchParams }) {
  const d = useJson<Record<string, MoveRow>>('moves.json');
  return (
    <section>
      <Crumbs items={[['Home', '#/'], ['Moves']]} />
      <h1>Moves</h1>
      <Async load={d}>{(m) => <MoveTable moves={m} query={query} />}</Async>
    </section>
  );
}

function MoveTable({ moves, query }: { moves: Record<string, MoveRow>; query: URLSearchParams }) {
  const [f, setF] = useState({ q: query.get('q') ?? '', type: query.get('type') ?? '', cat: query.get('cat') ?? '', sort: query.get('sort') ?? 'name' });
  const [page, setPage] = useState(1);
  const all = useMemo(() => Object.entries(moves), [moves]);
  const types = useMemo(() => Array.from(new Set(all.map(([, m]) => m.t))).sort(), [all]);
  const list = useMemo(() => {
    const q = f.q.trim().toLowerCase();
    const out = all.filter(([k, m]) => (!q || m.n.toLowerCase().includes(q) || k.toLowerCase().includes(q)) && (!f.type || m.t === f.type) && (!f.cat || m.c === f.cat));
    out.sort((a, b) => {
      if (f.sort === 'power') return b[1].p - a[1].p || a[1].n.localeCompare(b[1].n);
      if (f.sort === 'accuracy') return b[1].a - a[1].a || a[1].n.localeCompare(b[1].n);
      if (f.sort === 'learners') return b[1].lu + b[1].tm - (a[1].lu + a[1].tm) || a[1].n.localeCompare(b[1].n);
      return a[1].n.localeCompare(b[1].n);
    });
    return out;
  }, [all, f]);
  const pages = Math.max(1, Math.ceil(list.length / SIZE));
  const cur = Math.min(page, pages);
  const change = (p: Partial<typeof f>) => {
    const n = { ...f, ...p };
    setF(n);
    setPage(1);
    setQuery(n);
  };
  return (
    <>
      <div className="filters">
        <Field label="Search" value={f.q} onChange={(v) => change({ q: v })} placeholder="Move name" />
        <Sel label="Type" value={f.type} onChange={(v) => change({ type: v })} options={types.map((t): [string, string] => [t, t])} all="All types" />
        <Sel label="Category" value={f.cat} onChange={(v) => change({ cat: v })} options={[['Physical', 'Physical'], ['Special', 'Special'], ['Status', 'Status']]} all="All categories" />
        <Sel label="Sort by" value={f.sort === 'name' ? '' : f.sort} onChange={(v) => change({ sort: v || 'name' })} options={[['power', 'Power'], ['accuracy', 'Accuracy'], ['learners', 'Number of learners']]} all="Name" />
      </div>
      <p role="status">{list.length} moves</p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th scope="col">Move</th>
              <th scope="col">Type</th>
              <th scope="col">Category</th>
              <th scope="col">Power</th>
              <th scope="col">Accuracy</th>
              <th scope="col">Level-up</th>
              <th scope="col">Teachable</th>
            </tr>
          </thead>
          <tbody>
            {list.slice((cur - 1) * SIZE, cur * SIZE).map(([k, m]) => (
              <tr key={k}>
                <td>
                  <a href={'#/moves/' + k}>{m.n}</a>
                </td>
                <td>{m.t}</td>
                <td>{m.c}</td>
                <td>{dash(m.p)}</td>
                <td>{dash(m.a)}</td>
                <td>{m.lu}</td>
                <td>{m.tm}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pager page={cur} pages={pages} onPage={setPage} />
    </>
  );
}

export function MovePage({ k }: { k: string }) {
  const moves = useJson<Record<string, MoveRow>>('moves.json');
  const learners = useJson<MoveLearners>('moves/' + k + '.json');
  const names = useJson<Names>('names.json');
  return (
    <section>
      <Crumbs items={[['Home', '#/'], ['Moves', '#/moves'], [k]]} />
      <Async load={moves}>
        {(m) => {
          const mv = m[k];
          if (!mv) return <p role="alert">No move named {k} exists in the data.</p>;
          return (
            <>
              <h1>{mv.n}</h1>
              <p>
                <TypeBadges types={[mv.t]} base="#/moves?type=" />
              </p>
              <dl className="facts">
                <dt>Category</dt>
                <dd>{mv.c}</dd>
                <dt>Power</dt>
                <dd>{dash(mv.p)}</dd>
                <dt>Accuracy</dt>
                <dd>{dash(mv.a)}</dd>
              </dl>
              <p className="muted">A dash means the value is 0, variable or not extracted. PP and effect text have not been extracted, so they are not shown.</p>
              <Async load={learners}>
                {(l) => (
                  <Async load={names}>
                    {(nm) => (
                      <>
                        <h2>Learns by level-up ({l.lu.length})</h2>
                        {l.lu.length === 0 ? (
                          <p className="muted">No Pokémon learn this move by level-up.</p>
                        ) : (
                          <div className="table-wrap">
                            <table>
                              <thead>
                                <tr>
                                  <th scope="col">Pokémon</th>
                                  <th scope="col">Level</th>
                                </tr>
                              </thead>
                              <tbody>
                                {l.lu.map(([sk, lv], i) => (
                                  <tr key={sk + i}>
                                    <td>
                                      <SpeciesLink k={sk} names={nm} />
                                    </td>
                                    <td>{lv}</td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}
                        <h2>Teachable ({l.tm.length})</h2>
                        {l.tm.length === 0 ? (
                          <p className="muted">No Pokémon are recorded as able to be taught this move.</p>
                        ) : (
                          <ul className="chips">
                            {l.tm.map((sk) => (
                              <li key={sk}>
                                <SpeciesLink k={sk} names={nm} />
                              </li>
                            ))}
                          </ul>
                        )}
                      </>
                    )}
                  </Async>
                )}
              </Async>
            </>
          );
        }}
      </Async>
    </section>
  );
}

export function AbilitiesPage({ query }: { query: URLSearchParams }) {
  const d = useJson<Record<string, AbilityRow>>('abilities.json');
  return (
    <section>
      <Crumbs items={[['Home', '#/'], ['Abilities']]} />
      <h1>Abilities</h1>
      <Async load={d}>{(a) => <AbilityTable abilities={a} query={query} />}</Async>
    </section>
  );
}

function AbilityTable({ abilities, query }: { abilities: Record<string, AbilityRow>; query: URLSearchParams }) {
  const [q, setQ] = useState(query.get('q') ?? '');
  const [sort, setSort] = useState(query.get('sort') ?? 'name');
  const [page, setPage] = useState(1);
  const list = useMemo(() => {
    const n = q.trim().toLowerCase();
    const out = Object.entries(abilities).filter(([k, a]) => !n || a.n.toLowerCase().includes(n) || k.toLowerCase().includes(n) || (a.d ?? '').toLowerCase().includes(n));
    out.sort((a, b) => (sort === 'count' ? b[1].normal.length + b[1].hidden.length - (a[1].normal.length + a[1].hidden.length) : 0) || a[1].n.localeCompare(b[1].n));
    return out;
  }, [abilities, q, sort]);
  const pages = Math.max(1, Math.ceil(list.length / SIZE));
  const cur = Math.min(page, pages);
  return (
    <>
      <div className="filters">
        <Field label="Search" value={q} onChange={(v) => { setQ(v); setPage(1); setQuery({ q: v, sort }); }} placeholder="Name or description" />
        <Sel label="Sort by" value={sort === 'name' ? '' : sort} onChange={(v) => { setSort(v || 'name'); setPage(1); setQuery({ q, sort: v || 'name' }); }} options={[['count', 'Number of Pokémon']]} all="Name" />
      </div>
      <p role="status">{list.length} abilities</p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th scope="col">Ability</th>
              <th scope="col">Description</th>
              <th scope="col">Normal</th>
              <th scope="col">Hidden</th>
            </tr>
          </thead>
          <tbody>
            {list.slice((cur - 1) * SIZE, cur * SIZE).map(([k, a]) => (
              <tr key={k}>
                <td>
                  <a href={'#/abilities/' + k}>{a.n}</a>
                </td>
                <td>{a.d ?? <span className="muted">No description extracted</span>}</td>
                <td>{a.normal.length}</td>
                <td>{a.hidden.length}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pager page={cur} pages={pages} onPage={setPage} />
    </>
  );
}

export function AbilityPage({ k }: { k: string }) {
  const abilities = useJson<Record<string, AbilityRow>>('abilities.json');
  const names = useJson<Names>('names.json');
  return (
    <section>
      <Crumbs items={[['Home', '#/'], ['Abilities', '#/abilities'], [k]]} />
      <Async load={abilities}>
        {(all) => (
          <Async load={names}>
            {(nm) => {
              const a = all[k];
              if (!a) return <p role="alert">No ability named {k} exists in the data.</p>;
              const list = (keys: string[]) =>
                keys.length === 0 ? (
                  <p className="muted">None.</p>
                ) : (
                  <ul className="chips">
                    {keys.map((sk) => (
                      <li key={sk}>
                        <SpeciesLink k={sk} names={nm} />
                      </li>
                    ))}
                  </ul>
                );
              return (
                <>
                  <h1>{a.n}</h1>
                  <p>{a.d ?? 'No description was extracted for this ability.'}</p>
                  <h2>Pokémon with this as a normal ability ({a.normal.length})</h2>
                  {list(a.normal)}
                  <h2>Pokémon with this as a hidden ability ({a.hidden.length})</h2>
                  {list(a.hidden)}
                </>
              );
            }}
          </Async>
        )}
      </Async>
    </section>
  );
}
