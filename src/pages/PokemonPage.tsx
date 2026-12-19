import { useState } from 'react';
import { genderText } from '../utils/format';
import { useJson } from '../site/data';
import type { AbilityRef, Enc, Evo, FormRef, HeldData, ItemRow, MegaData, MoveRow, Names, Species, TmRow } from '../site/types';
import { SpeciesEncounters, useLegends } from './LegendaryPages';
import { Async, Crumbs, FORM_LABEL, REGIONS, Sel, SpeciesLink, TypeBadges, dash, fmt, levels, pct, todText } from '../site/ui';
const STATS = ['HP', 'Attack', 'Defense', 'Sp. Atk', 'Sp. Def', 'Speed'];
function EvoText({ e, items }: { e: Evo; items: Record<string, string> }) {
const raw = typeof e.param === 'string' && e.param.startsWith('ITEM_') && items[e.param] ? e.param : null;
const p = e.param_label ?? e.param_resolved ?? e.param;
return (
<>
{e.method_label}
{raw ? <> (<a href={'#/items/' + raw}>{items[raw]}</a>)</> : p !== null && p !== undefined && p !== '' ? ' (' + fmt(p) + ')' : ''}
{e.conditions ? ' – ' + fmt(e.conditions) : ''}
</>
);
}
export default function PokemonPage({ k }: { k: string }) {
return (
<section>
<Loader k={k} />
</section>
);
}
function Loader({ k }: { k: string }) {
const sp = useJson<Species>('species/' + k + '.json');
return <Async load={sp}>{(s) => <Entry key={s.base ?? s.k} k={s.base ?? s.k} initial={k} />}</Async>;
}
function Entry({ k, initial }: { k: string; initial: string }) {
const main = useJson<Species>('species/' + k + '.json');
const names = useJson<Names>('names.json');
const mv = useJson<Record<string, MoveRow>>('moves.json');
return <Async load={main}>{(m) => <Async load={names}>{(nm) => <Async load={mv}>{(mvs) => <Shell m={m} names={nm} moves={mvs} initial={initial} />}</Async>}</Async>}</Async>;
}
function FormPicker({ forms, sel, onPick }: { forms: FormRef[]; sel: string; onPick: (k: string) => void }) {
if (forms.length <= 8) {
return (
<div className="tabs" role="tablist" aria-label="Forms">
{forms.map((f) => (
<button key={f.k} type="button" role="tab" aria-selected={sel === f.k} className={sel === f.k ? 'on' : ''} onClick={() => onPick(f.k)}>
{f.label}
</button>
))}
</div>
);
}
return (
<div className="filters">
<Sel label="Form" value={sel} onChange={(v) => onPick(v || forms[0].k)} options={forms.map((f): [string, string] => [f.k, f.label])} all={forms[0].label} />
</div>
);
}
function Shell({ m, names, moves, initial }: { m: Species; names: Names; moves: Record<string, MoveRow>; initial: string }) {
const forms = m.forms ?? [];
const [sel, setSel] = useState<string>(forms.some((f) => f.k === initial) ? initial : m.k);
const cur = useJson<Species>('species/' + sel + '.json');
const pick = (key: string) => {
setSel(key);
window.history.replaceState(null, '', '#/pokedex/' + key);
};
return (
<>
<Crumbs items={[['Home', '#/'], ['Pokédex', '#/pokedex'], [m.n]]} />
<h1>
{m.n} <span className="muted">#{m.num || '?'}</span>
</h1>
{forms.length > 1 && <FormPicker forms={forms} sel={sel} onPick={pick} />}
<Async load={cur}>{(s) => <View s={s} names={names} moves={moves} />}</Async>
</>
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
<th scope="col">Encounter rate</th>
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
function View({ s, names, moves }: { s: Species; names: Names; moves: Record<string, MoveRow> }) {
const [filter, setFilter] = useState('');
const tmData = useJson<TmRow[]>('tms.json');
const tmOf: Record<string, string> = tmData.status === 'ready' ? Object.fromEntries(tmData.data.map((r) => [r.move, r.id])) : {};
const itemRows = useJson<ItemRow[]>('items.json');
const megaData = useJson<MegaData>('mega.json');
const heldData = useJson<HeldData>('held.json');
const itemNames: Record<string, string> = itemRows.status === 'ready' ? Object.fromEntries(itemRows.data.map((r) => [r.k, r.n])) : {};
const megaFrom = megaData.status === 'ready' ? megaData.data.links.filter((l) => l.base === s.k) : [];
const megaOf = megaData.status === 'ready' ? megaData.data.links.filter((l) => l.form === s.k) : [];
const heldRows = heldData.status === 'ready' ? (heldData.data.species[s.k] ?? []) : [];
const heldBoost = heldData.status === 'ready' ? heldData.data.boost : '';
const legends = useLegends();
const allLegends = legends.status === 'ready' ? legends.data.encounters : [];
const myLegends = allLegends.filter((x) => x.species === s.k);
const legendKind = myLegends.some((x) => x.tab === 'roaming') ? 'roaming' : myLegends.some((x) => x.tab === 'static') ? 'static' : 'legendary';
const fidx = useJson<Record<string, { base: string }>>('form_index.json');
const groupOf = (k: string): string => (fidx.status === 'ready' ? (fidx.data[k]?.base ?? k) : k);
const otherForms = Array.from(new Set(allLegends.filter((x) => x.species !== s.k && groupOf(x.species) === groupOf(s.k)).map((x) => x.species)));
const links = (keys: string[]) => keys.map((x, i) => <span key={x + i}>{i > 0 && ', '}<SpeciesLink k={x} names={names} /></span>);
const byRegion = new Map<string, Enc[]>();
for (const e of s.enc) {
const r = e.region ?? 'Other locations';
const a = byRegion.get(r);
if (a) a.push(e);
else byRegion.set(r, [e]);
}
const regionOrder = [...REGIONS, 'Other locations'].filter((r) => byRegion.has(r));
const wild = s.enc.length > 0;
const places = new Set(s.enc.map((e) => e.grp ?? e.place)).size;
const f = filter.trim().toLowerCase();
const teach = [...s.tm].sort((a, b) => (moves[a]?.n ?? a).localeCompare(moves[b]?.n ?? b)).filter((mk) => !f || (moves[mk]?.n ?? '').toLowerCase().includes(f));
const mvLink = (mk: string) => <a href={'#/moves/' + mk}>{moves[mk]?.n ?? '…'}</a>;
return (
<>
<p className="muted">
{s.form === 'transformation' || s.form === 'special' ? <span className="tag">{s.form_note ?? FORM_LABEL[s.form]}</span> : null}
{s.g ? <span className="tag">Generation {s.g}</span> : null}
</p>
<TypeBadges types={s.t} />
{s.cat && <p className="muted">{s.cat}</p>}
{s.desc ? <p>{s.desc}</p> : <p className="muted">No Pokédex description is available for this entry.</p>}
<div className="card">
<h2>How to obtain</h2>
{wild && <p>Found in the wild in {places} {places === 1 ? 'location' : 'locations'} (see below).</p>}
{s.evo_from.length > 0 && <p>Evolves from {links(s.evo_from.map((e) => e.source ?? ''))}; obtaining it depends on the earlier form.</p>}
{s.form === 'transformation' && <p>This is a battle-only transformation ({s.form_note}). It is not an independently obtainable Pokémon.</p>}
{megaOf.map((l, i) => (
<p key={'mo' + i}>
Mega Evolves from <SpeciesLink k={l.base} names={names} /> holding the <a href={'#/items/' + l.item}>{itemNames[l.item] ?? '…'}</a>.
</p>
))}
{myLegends.length > 0 && <p>Can be met as a {legendKind} Pokémon (see below).</p>}
{myLegends.length === 0 && otherForms.length > 0 && <p>This form cannot be met as a legendary or static Pokémon itself. Another form ({links(otherForms)}) can; open that form to see where.</p>}
{legends.status === 'ready' && myLegends.length === 0 && otherForms.length === 0 && !wild && s.evo_from.length === 0 && s.form !== 'transformation' && (
<p>How to obtain this Pokémon has not been documented yet. That does not mean it cannot be obtained.</p>
)}
</div>
<>
<h2>Base stats</h2>
<StatsTable s={s} />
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
<h2>Evolution family</h2>
{s.family.length > 1 ? <p>Family: {links(s.family)}</p> : <p>This Pokémon has no evolution relatives recorded.</p>}
{s.evo_from.length > 0 && (
<>
<h3>Evolves from</h3>
<ul>
{s.evo_from.map((e, i) => (
<li key={i}>
<SpeciesLink k={e.source ?? ''} names={names} />: <EvoText e={e} items={itemNames} />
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
<SpeciesLink k={e.to ?? ''} names={names} />: <EvoText e={e} items={itemNames} />
</li>
))}
</ul>
</>
)}
{megaFrom.length > 0 && (
<>
<h3>Mega Evolution</h3>
<ul>
{megaFrom.map((l, i) => (
<li key={'mf' + i}>
<SpeciesLink k={l.form} names={names} /> – holding the <a href={'#/items/' + l.item}>{itemNames[l.item] ?? '…'}</a>
</li>
))}
</ul>
</>
)}
{wild && (
<>
<h2>Wild encounters</h2>
<p className="muted">Chance is the probability of this Pokémon once a wild encounter starts, within its own table. Encounter rate is the table&apos;s raw game value and is not a percentage. Chances from different tables are not combined.</p>
{regionOrder.map((r) => (
<div key={r}>
<h3>{r}</h3>
<EncRows rows={byRegion.get(r) ?? []} />
</div>
))}
</>
)}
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
{myLegends.length > 0 && <SpeciesEncounters list={myLegends} all={allLegends} />}
{heldRows.length > 0 && (
<>
<h2>Held items</h2>
<ul>
{heldRows.map((h, i) => (
<li key={h.item + i}>
<a href={'#/items/' + h.item}>{itemNames[h.item] ?? '…'}</a>
{h.event ? ' – held in its scripted encounter' : h.gift ? ' – held when gifted' : h.pct === null ? '' : ' – ' + h.pct + '%' + (h.boosted !== null && h.boosted !== h.pct ? ' (' + h.boosted + '% with a lead Pokémon that has ' + heldBoost + ')' : '')}
</li>
))}
</ul>
</>
)}
<h2>Level-up moves</h2>
{s.lu.length === 0 ? (
<p className="muted">{s.official ? 'No level-up moves recorded.' : 'No level-up moves are recorded for this form.'}</p>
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
<li key={mk}>
{mvLink(mk)}
{tmOf[mk] ? <a className="tag" href={'#/tms-and-hms?q=' + tmOf[mk]}>{tmOf[mk]}</a> : null}
</li>
))}
</ul>
</>
)}
</>
);
}
