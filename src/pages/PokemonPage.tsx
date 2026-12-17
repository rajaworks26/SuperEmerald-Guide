import { genderText, sourceLabel, sourceUrl } from '../utils/format';
import { useJson } from '../site/data';
import type { Enc, Evo, MoveRow, Names, Species } from '../site/types';
import { Async, Crumbs, FORM_LABEL, REGIONS, SpeciesLink, TypeBadges, dash, fmt, levels, pct } from '../site/ui';

const STATS = ['HP', 'Attack', 'Defense', 'Sp. Atk', 'Sp. Def', 'Speed'];

function evoText(e: Evo): string {
  const p = e.param_label ?? e.param_resolved ?? e.param;
  return e.method_label + (p !== null && p !== undefined && p !== '' ? ' (' + fmt(p) + ')' : '') + (e.conditions ? ' – ' + fmt(e.conditions) : '');
}

export default function PokemonPage({ k }: { k: string }) {
  const sp = useJson<Species>('species/' + k + '.json');
  const names = useJson<Names>('names.json');
  const mv = useJson<Record<string, MoveRow>>('moves.json');
  return (
    <section>
      <Crumbs items={[['Home', '#/'], ['Pokédex', '#/pokedex'], [k]]} />
      <Async load={sp}>{(s) => <Async load={names}>{(nm) => <Async load={mv}>{(m) => <View s={s} names={nm} moves={m} />}</Async>}</Async>}</Async>
    </section>
  );
}

function EncRows({ rows }: { rows: Enc[] }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th scope="col">Location</th>
            <th scope="col">Method</th>
            <th scope="col">Time</th>
            <th scope="col">Condition</th>
            <th scope="col">Levels</th>
            <th scope="col">Slot chance</th>
            <th scope="col">Table rate (raw)</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((e, i) => (
            <tr key={i}>
              <td>
                <a href={'#/locations/' + e.map}>{e.place ?? e.map}</a>
                <div className="muted">{e.map}</div>
              </td>
              <td>{e.method}</td>
              <td>{e.tod}</td>
              <td>{e.post ? 'After the Sinnoh League' : 'Normal'}</td>
              <td>{levels(e.min, e.max)}</td>
              <td>{pct(e.pct)}</td>
              <td>{e.rate ?? 'n/a'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function View({ s, names, moves }: { s: Species; names: Names; moves: Record<string, MoveRow> }) {
  const links = (keys: string[]) => keys.map((x, i) => <span key={x + i}>{i > 0 && ', '}<SpeciesLink k={x} names={names} /></span>);
  const byRegion = new Map<string, Enc[]>();
  for (const e of s.enc) {
    const r = e.region ?? 'Region not resolved';
    const a = byRegion.get(r);
    if (a) a.push(e);
    else byRegion.set(r, [e]);
  }
  const regionOrder = [...REGIONS, 'Region not resolved'].filter((r) => byRegion.has(r));
  const wild = s.enc.length > 0;
  const teach = [...s.tm].sort((a, b) => (moves[a]?.n ?? a).localeCompare(moves[b]?.n ?? b));
  const mvLink = (mk: string) => <a href={'#/moves/' + mk}>{moves[mk]?.n ?? mk}</a>;
  return (
    <>
      <h1>
        {s.n} <span className="muted">#{s.num || '?'}</span>
      </h1>
      <p className="muted">
        {s.k}
        {FORM_LABEL[s.form] ? <span className="tag">{FORM_LABEL[s.form]}</span> : null}
        {s.official ? <span className="tag">Creator Pokédex</span> : <span className="tag">Additional form</span>}
      </p>
      <TypeBadges types={s.t} />
      {s.form_note && <p className="alert">{s.form_note}</p>}
      {s.cat && <p className="muted">{s.cat}</p>}
      {s.desc ? <p>{s.desc}</p> : <p className="muted">No Pokédex description is available for this entry in the creator database.</p>}

      <div className="card">
        <h2>How to obtain</h2>
        {wild && <p>Wild encounters are documented on {new Set(s.enc.map((e) => e.map)).size} maps (below).</p>}
        {s.evo_from.length > 0 && <p>Evolves from {links(s.evo_from.map((e) => e.source ?? ''))}; obtaining it depends on the earlier form.</p>}
        {s.form === 'transformation' && <p>This is a battle-only transformation ({s.form_note}). It is not an independently obtainable Pokémon.</p>}
        {!wild && s.evo_from.length === 0 && s.form !== 'transformation' && (
          <p>Acquisition information has not yet been documented for this Pokémon. Gifts, trades, static encounters, eggs and shops are not covered yet, so this does not mean it is unobtainable.</p>
        )}
      </div>

      <h2>Base stats</h2>
      <table className="stats">
        <tbody>
          {STATS.map((label, i) => {
            const v = s.s[i] ?? null;
            return (
              <tr key={label}>
                <th scope="row">{label}</th>
                <td>{v ?? '—'}</td>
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
            <td>{s.bst}</td>
            <td />
          </tr>
        </tbody>
      </table>
      <p className="muted">Types from: {s.types_source}.</p>

      <h2>Abilities</h2>
      <ul>
        {s.abilities.length === 0 && <li>None recorded.</li>}
        {s.abilities.map((a) => (
          <li key={a.k}>
            <a href={'#/abilities/' + a.k}>{a.n}</a>
            {a.hidden ? <span className="tag">Hidden</span> : null}
            {a.d ? <div className="muted">{a.d}</div> : null}
          </li>
        ))}
      </ul>

      <h2>Details</h2>
      <dl className="facts">
        <dt>Catch rate</dt>
        <dd>{s.catch ?? '—'}</dd>
        <dt>Gender</dt>
        <dd>{genderText(s.gender as unknown as Parameters<typeof genderText>[0])}</dd>
        <dt>Egg groups</dt>
        <dd>{s.egg.length ? s.egg.join(', ') : '—'}</dd>
      </dl>

      <h2>Evolution family</h2>
      {s.family.length > 1 ? <p>Family: {links(s.family)}</p> : <p>This Pokémon has no evolution relatives recorded.</p>}
      {s.evo_from.length > 0 && (
        <>
          <h3>Evolves from</h3>
          <ul>
            {s.evo_from.map((e, i) => (
              <li key={i}>
                <SpeciesLink k={e.source ?? ''} names={names} />: {evoText(e)}
              </li>
            ))}
          </ul>
        </>
      )}
      {s.evo_to.length > 0 && (
        <>
          <h3>Evolves into</h3>
          <ul>
            {s.evo_to.map((e, i) => (
              <li key={i}>
                <SpeciesLink k={e.to ?? ''} names={names} />: {evoText(e)}
              </li>
            ))}
          </ul>
        </>
      )}

      <h2>Wild encounters</h2>
      <p className="muted">Slot chance is the probability of this Pokémon once a wild encounter starts. It is not the chance that an encounter starts; the raw table rate is shown separately. Only tables the game reads are listed here.</p>
      {!wild && <p>No wild encounter tables are documented for this Pokémon.</p>}
      {regionOrder.map((r) => (
        <div key={r}>
          <h3>{r}</h3>
          <EncRows rows={byRegion.get(r) ?? []} />
        </div>
      ))}
      {s.enc_unread.length > 0 && (
        <details>
          <summary>{s.enc_unread.length} table entries in the data that the game does not read (not acquisition locations)</summary>
          <EncRows rows={s.enc_unread} />
        </details>
      )}
      {s.facility.length > 0 && (
        <>
          <h3>Battle facility (not wild encounters)</h3>
          <ul>
            {s.facility.map((f, i) => (
              <li key={i}>
                {f.group ?? 'Facility'}: {f.label}, levels {levels(f.min, f.max)}
              </li>
            ))}
          </ul>
        </>
      )}

      <h2>Level-up moves</h2>
      {s.lu.length === 0 ? (
        <p className="muted">{s.official ? 'No level-up moves recorded.' : 'Learnsets exist only for entries in the creator Pokédex.'}</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th scope="col">Level</th>
                <th scope="col">Move</th>
                <th scope="col">Type</th>
                <th scope="col">Category</th>
                <th scope="col">Power</th>
                <th scope="col">Accuracy</th>
              </tr>
            </thead>
            <tbody>
              {s.lu.map(([lv, mk], i) => (
                <tr key={mk + i}>
                  <td>{lv}</td>
                  <td>{mvLink(mk)}</td>
                  <td>{moves[mk]?.t ?? '—'}</td>
                  <td>{moves[mk]?.c ?? '—'}</td>
                  <td>{dash(moves[mk]?.p ?? 0)}</td>
                  <td>{dash(moves[mk]?.a ?? 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <h2>Teachable moves</h2>
      {teach.length === 0 ? (
        <p className="muted">None recorded.</p>
      ) : (
        <ul className="chips">
          {teach.map((mk) => (
            <li key={mk}>{mvLink(mk)}</li>
          ))}
        </ul>
      )}

      <h2>Source</h2>
      {s.src ? (
        <p>
          <a href={sourceUrl(s.src as unknown as Parameters<typeof sourceUrl>[0])}>{sourceLabel(s.src as unknown as Parameters<typeof sourceLabel>[0])}</a>
        </p>
      ) : (
        <p className="muted">No source reference recorded.</p>
      )}
    </>
  );
}
