import { useState } from 'react';
import { genderText, sourceLabel, sourceUrl } from '../utils/format';
import { useJson } from '../site/data';
import type { AbilityRef, Enc, Evo, MoveRow, Names, Species } from '../site/types';
import { Async, Crumbs, FORM_LABEL, REGIONS, SpeciesLink, TypeBadges, dash, fmt, levels, pct, todText } from '../site/ui';
const STATS = ['HP', 'Attack', 'Defense', 'Sp. Atk', 'Sp. Def', 'Speed'];
function evoText(e: Evo): string {
const p = e.param_label ?? e.param_resolved ?? e.param;
return e.method_label + (p !== null && p !== undefined && p !== '' ? ' (' + fmt(p) + ')' : '') + (e.conditions ? ' – ' + fmt(e.conditions) : '');
}
export default function PokemonPage({ k }: { k: string }) {
return (
<section>
<Loader k={k} />
</section>
);
}
function Loader({ k, initial }: { k: string; initial?: string }) {
const sp = useJson<Species>('species/' + k + '.json');
const names = useJson<Names>('names.json');
const mv = useJson<Record<string, MoveRow>>('moves.json');
return (
<Async load={sp}>
{(s) =>
s.base ? (
<Loader key={s.base} k={s.base} initial={k} />
) : (
<Async load={names}>{(nm) => <Async load={mv}>{(m) => <View s={s} names={nm} moves={m} initial={initial} />}</Async>}</Async>
)
}
</Async>
);
}
type Row = { e: Enc; tods: string[]; subs: string[] };
function mergeEnc(rows: Enc[]): Row[] {
const m = new Map<string, Row>();
for (const e of rows) {
const key = JSON.stringify([e.grp ?? e.place, e.method, e.rod, e.post, e.min, e.max, e.pct, e.rate, e.slots]);
const hit = m.get(key);
if (hit) {
if (!hit.tods.includes(e.tod)) hit.tods.push(e.tod);
if (e.sub && !hit.subs.includes(e.sub)) hit.subs.push(e.sub);
} else m.set(key, { e, tods: [e.tod], subs: e.sub ? [e.sub] : [] });
}
return Array.from(m.values());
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
<th scope="col">Chance</th>
<th scope="col">Table rate</th>
</tr>
</thead>
<tbody>
{mergeEnc(rows).map(({ e, tods, subs }, i) => (
<tr key={i}>
<td>
{e.grp ? <a href={'#/locations/' + e.grp}>{e.place ?? 'Unnamed area'}</a> : (e.place ?? 'Unnamed area')}
{subs.length > 0 && <div className="muted">{subs.length > 4 ? subs.length + ' areas' : subs.join(', ')}</div>}
</td>
<td>{e.method}</td>
<td>{todText(tods)}</td>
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
function StatsTable({ s }: { s: Species }) {
return (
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
);
}
function uniqAbilities(list: AbilityRef[]): Array<AbilityRef & { both: boolean }> {
const out: Array<AbilityRef & { both: boolean }> = [];
for (const a of list) {
const hit = out.find((x) => x.k === a.k);
if (hit) {
hit.both = hit.both || hit.hidden !== a.hidden;
hit.hidden = hit.hidden && a.hidden;
} else out.push({ ...a, both: false });
}
return out;
}
function Abilities({ list }: { list: AbilityRef[] }) {
const u = uniqAbilities(list);
if (u.length === 0) return <p className="muted">None recorded.</p>;
return (
<ul>
{u.map((a) => (
<li key={a.k}>
<a href={'#/abilities/' + a.k}>{a.n}</a>
{a.hidden ? <span className="tag">Hidden</span> : null}
{a.both ? <span className="tag">Also hidden</span> : null}
{a.d ? <div className="muted">{a.d}</div> : null}
</li>
))}
</ul>
);
}
function FormPanel({ s, label }: { s: Species; label: string }) {
return (
<div className="card formpanel">
<h3>{label}</h3>
{s.form_note && s.form !== 'regular' && <p className="muted">{s.form_note}. {s.form === 'transformation' ? 'This is a battle-only transformation, not an independently obtainable Pokémon.' : ''}</p>}
<TypeBadges types={s.t} />
<div className="twocol">
<div>
<h4>Base stats</h4>
<StatsTable s={s} />
</div>
<div>
<h4>Abilities</h4>
<Abilities list={s.abilities} />
<dl className="facts">
<dt>Catch rate</dt>
<dd>{s.catch ?? '—'}</dd>
<dt>Gender</dt>
<dd>{genderText(s.gender as unknown as Parameters<typeof genderText>[0])}</dd>
<dt>Egg groups</dt>
<dd>{s.egg.length ? s.egg.join(', ') : '—'}</dd>
</dl>
</div>
</div>
{s.desc && <p>{s.desc}</p>}
</div>
);
}
function FormLoad({ k, label }: { k: string; label: string }) {
const f = useJson<Species>('species/' + k + '.json');
return <Async load={f}>{(x) => <FormPanel s={x} label={label} />}</Async>;
}
function Forms({ s, initial }: { s: Species; initial?: string }) {
const forms = s.forms ?? [];
const [sel, setSel] = useState<string>(initial && forms.some((f) => f.k === initial) ? initial : '');
const cur = forms.find((f) => f.k === sel);
return (
<>
<h2>Forms and transformations</h2>
<p className="muted">Battle-only transformations are listed here instead of as separate Pokédex entries. Select a form to see its own types, stats and abilities.</p>
<div className="tabs" role="tablist" aria-label="Forms">
<button type="button" role="tab" aria-selected={sel === ''} className={sel === '' ? 'on' : ''} onClick={() => setSel('')}>
Base Form
</button>
{forms.map((f) => (
<button key={f.k} type="button" role="tab" aria-selected={sel === f.k} className={sel === f.k ? 'on' : ''} onClick={() => setSel(f.k)}>
{f.dn}
</button>
))}
</div>
{cur ? <FormLoad key={cur.k} k={cur.k} label={cur.dn} /> : <FormPanel s={s} label={'Base Form: ' + s.dn} />}
</>
);
}
function View({ s, names, moves, initial }: { s: Species; names: Names; moves: Record<string, MoveRow>; initial?: string }) {
const [filter, setFilter] = useState('');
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
const places = new Set(s.enc.map((e) => e.grp ?? e.place)).size;
const f = filter.trim().toLowerCase();
const teach = [...s.tm].sort((a, b) => (moves[a]?.n ?? a).localeCompare(moves[b]?.n ?? b)).filter((mk) => !f || (moves[mk]?.n ?? '').toLowerCase().includes(f));
const mvLink = (mk: string) => <a href={'#/moves/' + mk}>{moves[mk]?.n ?? '…'}</a>;
const hasForms = (s.forms ?? []).length > 0;
return (
<>
<Crumbs items={[['Home', '#/'], ['Pokédex', '#/pokedex'], [s.dn]]} />
<h1>
{s.dn} <span className="muted">#{s.num || '?'}</span>
</h1>
<p className="muted">
{FORM_LABEL[s.form] ? <span className="tag">{FORM_LABEL[s.form]}</span> : null}
{s.official ? <span className="tag">Creator Pokédex</span> : <span className="tag">Additional form</span>}
{s.g ? <span className="tag">Generation {s.g}</span> : null}
</p>
<TypeBadges types={s.t} />
{s.form_note && s.form !== 'regular' && !hasForms && <p className="alert">{s.form_note}</p>}
{s.cat && <p className="muted">{s.cat}</p>}
{s.desc ? <p>{s.desc}</p> : <p className="muted">No Pokédex description is available for this entry in the creator database.</p>}
<div className="card">
<h2>How to obtain</h2>
{wild && <p>Wild encounters are documented in {places} {places === 1 ? 'location' : 'locations'} (below).</p>}
{s.evo_from.length > 0 && <p>Evolves from {links(s.evo_from.map((e) => e.source ?? ''))}; obtaining it depends on the earlier form.</p>}
{s.form === 'transformation' && <p>This is a battle-only transformation ({s.form_note}). It is not an independently obtainable Pokémon.</p>}
{hasForms && <p>Its battle-only transformations are listed under Forms and transformations.</p>}
{!wild && s.evo_from.length === 0 && s.form !== 'transformation' && (
<p>Acquisition information has not yet been documented for this Pokémon. Gifts, trades, static encounters, eggs and shops are not covered yet, so this does not mean it is unobtainable.</p>
)}
</div>
{hasForms && <Forms s={s} initial={initial} />}
{!hasForms && (
<>
<h2>Base stats</h2>
<StatsTable s={s} />
<p className="muted">Types from: {s.types_source}.</p>
<h2>Abilities</h2>
<Abilities list={s.abilities} />
<h2>Details</h2>
<dl className="facts">
<dt>Catch rate</dt>
<dd>{s.catch ?? '—'}</dd>
<dt>Gender</dt>
<dd>{genderText(s.gender as unknown as Parameters<typeof genderText>[0])}</dd>
<dt>Egg groups</dt>
<dd>{s.egg.length ? s.egg.join(', ') : '—'}</dd>
</dl>
</>
)}
{hasForms && (
<>
<h2>Details</h2>
<p className="muted">Types come from: {s.types_source}.</p>
</>
)}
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
<p className="muted">Chance is the probability of this Pokémon once a wild encounter starts. It is not the chance that an encounter starts; the raw table rate is shown separately. Only tables the game reads are listed, and chances from different tables are never added together.</p>
{!wild && <p>No wild encounter tables are documented for this Pokémon.</p>}
{regionOrder.map((r) => (
<div key={r}>
<h3>{r}</h3>
<EncRows rows={byRegion.get(r) ?? []} />
</div>
))}
{s.facility.length > 0 && (
<>
<h3>Battle facility (not wild encounters)</h3>
<ul>
{s.facility.map((x, i) => (
<li key={i}>
{x.group ? x.group.replace(/^g/, '').replace(/WildMonHeaders$/, '').replace(/([a-z])([A-Z])/g, '$1 $2') : 'Facility'}: levels {levels(x.min, x.max)}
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
{s.tm.length === 0 ? (
<p className="muted">None recorded.</p>
) : (
<>
<div className="filters">
<label>
Filter moves
<input type="search" value={filter} placeholder="Move name" onChange={(e) => setFilter(e.target.value)} />
</label>
</div>
<ul className="chips">
{teach.map((mk) => (
<li key={mk}>{mvLink(mk)}</li>
))}
</ul>
</>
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
