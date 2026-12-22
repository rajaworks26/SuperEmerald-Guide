import { useRef, useState } from 'react';
import { genderText } from '../utils/format';
import { useJson } from '../site/data';
import type { AbilityRef, AbilityRow, Enc, Evo, FormChange, FormChanges, FormRef, HeldData, ItemRow, LegendEnc, MegaData, MoveRow, Names, Species, TmRow } from '../site/types';
import { SpeciesEncounters, useLegends } from './LegendaryPages';
import { Async, Crumbs, FORM_LABEL, REGIONS, Sel, SpeciesLink, TypeBadges, dash, fmt, levels, pct, todText } from '../site/ui';
const STATS = ['HP', 'Attack', 'Defense', 'Sp. Atk', 'Sp. Def', 'Speed'];
function conditionText(v: unknown): string {
const raw = fmt(v);
if (!raw) return '';
const region = raw.match(/REGION_(ALOLA|GALAR|HISUI|PALDEA|HOENN|KANTO|JOHTO|SINNOH)/);
if (region) {
const name = region[1].charAt(0) + region[1].slice(1).toLowerCase();
return raw.includes('IF_NOT_REGION') ? 'outside ' + name : 'in ' + name;
}
return raw.replace(/[{}]/g, '').replace(/_/g, ' ').toLowerCase();
}
function EvoText({ e, items }: { e: Evo; items: Record<string, string> }) {
const raw = typeof e.param === 'string' && e.param.startsWith('ITEM_') && items[e.param] ? e.param : null;
const p = e.param_label ?? e.param_resolved ?? e.param;
const cond = conditionText(e.conditions);
return (
<>
{e.method_label}
{raw ? <> (<a href={'#/items/' + raw}>{items[raw]}</a>)</> : p !== null && p !== undefined && p !== '' ? ' (' + fmt(p) + ')' : ''}
{cond ? ' – ' + cond : ''}
</>
);
}
function paramText(param: string, moves: Record<string, MoveRow>): string {
if (param.startsWith('MOVE_')) return moves[param]?.n ?? param.replace('MOVE_', '').replace(/_/g, ' ').toLowerCase();
if (param.startsWith('ABILITY_')) return param.replace('ABILITY_', '').replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
if (param === 'DAY') return 'during the day';
if (param === 'NIGHT') return 'at night';
if (param === 'STATUS1_ICY_ANY') return 'while not frozen';
if (/^\d+$/.test(param)) return '';
return param.replace(/_/g, ' ').toLowerCase();
}
function ChangeText({ c, form, speciesName, itemNames, moves }: { c: FormChange; form: FormRef; speciesName: string; itemNames: Record<string, string>; moves: Record<string, MoveRow> }) {
const item = c.item && c.item !== 'ITEM_NONE' ? <a href={'#/items/' + c.item}>{itemNames[c.item] ?? c.item.replace('ITEM_', '').replace(/_/g, ' ').toLowerCase()}</a> : null;
const params = c.params.filter((x) => !x.startsWith('ITEM_')).map((x) => paramText(x, moves)).filter(Boolean);
const extra = params.length ? ' (' + params.join(', ') + ')' : '';
switch (c.method) {
case 'FORM_CHANGE_ITEM_HOLD':
return c.item === 'ITEM_NONE' || !item ? <>Default form when {speciesName} is not holding a form-changing item{extra}.</> : <>Hold the {item} to take this form{extra}.</>;
case 'FORM_CHANGE_ITEM_USE':
return <>Use the {item} on {speciesName}{extra}.</>;
case 'FORM_CHANGE_ITEM_USE_MULTICHOICE':
return <>Use the {item} and choose {form.label}.</>;
case 'FORM_CHANGE_BATTLE_MEGA_EVOLUTION_ITEM':
return <>Battle-only form. Mega Evolve in battle while holding the {item}.</>;
case 'FORM_CHANGE_BATTLE_MEGA_EVOLUTION_MOVE':
return <>Battle-only form. Mega Evolve in battle by using {params.join(', ') || 'the required move'}.</>;
case 'FORM_CHANGE_BATTLE_PRIMAL_REVERSION':
return <>Battle-only form. Primal Reversion activates in battle{item ? <> while holding the {item}</> : null}.</>;
case 'FORM_CHANGE_BATTLE_ULTRA_BURST':
return <>Battle-only form. Use Ultra Burst in battle{item ? <> while holding the {item}</> : null}.</>;
case 'FORM_CHANGE_BATTLE_GIGANTAMAX':
return <>Battle-only form. Gigantamax in battle.</>;
case 'FORM_CHANGE_BATTLE_TERASTALLIZATION':
return <>Battle-only form. Terastallize in battle.</>;
case 'FORM_CHANGE_MOVE':
return <>Change form by using {params.join(', ') || 'the required move'}.</>;
default:
return <>{c.method.replace('FORM_CHANGE_', '').replace(/_/g, ' ').toLowerCase().replace(/^./, (x) => x.toUpperCase())}{item ? <> with the {item}</> : null}{extra}.</>;
}
}
function FormOverview({ speciesName, forms, sel, onPick, abilities, names, itemNames, moves, changes, legends }: { speciesName: string; forms: FormRef[]; sel: string; onPick: (k: string) => void; abilities: Record<string, AbilityRow>; names: Names; itemNames: Record<string, string>; moves: Record<string, MoveRow>; changes: FormChanges; legends: LegendEnc[] }) {
if (forms.length <= 1) return null;
return (
<section aria-labelledby="forms-heading">
<h2 id="forms-heading">Forms</h2>
<p className="muted">Every form stays on this {speciesName} page. Select a form to see its full stats, locations and moves below.</p>
<details open={forms.length <= 8}>
<summary>All {forms.length} forms</summary>
<div className="grid form-grid">
{forms.map((form) => {
const formChanges = changes[form.k] ?? [];
const formLegends = legends.filter((e) => e.species === form.k);
const abilityNames = (form.ab ?? []).map((a) => abilities[a]?.n ?? a).join(', ');
const hiddenNames = (form.ha ?? []).map((a) => abilities[a]?.n ?? a).join(', ');
const hasRoute = (form.e ?? 0) > 0 || (form.evo_from?.length ?? 0) > 0 || formChanges.length > 0 || formLegends.length > 0;
return (
<article key={form.k} className={'card form-card' + (sel === form.k ? ' selected' : '')}>
<h3>{form.dn}</h3>
<p className="muted">{speciesName} · {form.label} form{form.note ? ' · ' + form.note : ''}</p>
<TypeBadges types={form.t ?? []} />
<p><strong>BST:</strong> {form.bst ?? '—'}{abilityNames ? <><br /><strong>Abilities:</strong> {abilityNames}</> : null}{hiddenNames ? <><br /><strong>Hidden:</strong> {hiddenNames}</> : null}</p>
<ul>
{(form.e ?? 0) > 0 && <li>Found in the wild{(form.r?.length ?? 0) ? ' in ' + form.r?.join(', ') : ''}{(form.places ?? 0) ? ' (' + form.places + ' ' + (form.places === 1 ? 'location' : 'locations') + ')' : ''}.</li>}
{(form.evo_from ?? []).map((e, i) => <li key={'from' + i}>Evolves from <SpeciesLink k={e.source ?? ''} names={names} />: <EvoText e={e} items={itemNames} />.</li>)}
{(form.evo_to ?? []).map((e, i) => <li key={'to' + i}>Evolves into <SpeciesLink k={e.to ?? ''} names={names} />: <EvoText e={e} items={itemNames} />.</li>)}
{formChanges.map((c, i) => <li key={'change' + i}><ChangeText c={c} form={form} speciesName={speciesName} itemNames={itemNames} moves={moves} /></li>)}
{formLegends.map((e) => <li key={e.id}>{e.tab === 'roaming' ? 'Roaming encounter' : 'Legendary or static encounter'}: {e.link ? <a href={'#/locations/' + e.link}>{e.place}{e.sub ? ' – ' + e.sub : ''}</a> : e.place + (e.sub ? ' – ' + e.sub : '')}, {e.region}, level {e.level}.</li>)}
{form.form === 'transformation' && formChanges.length === 0 && <li>Battle-only transformation. It is not an independently obtainable Pokémon.</li>}
{!hasRoute && form.form !== 'transformation' && <li>No obtainable route is documented for this form in the current patch data.</li>}
</ul>
<button type="button" onClick={() => onPick(form.k)} aria-pressed={sel === form.k}>{sel === form.k ? 'Selected form' : 'View ' + form.label + ' form'}</button>
</article>
);
})}
</div>
</details>
</section>
);
}
export default function PokemonPage({ k, query }: { k: string; query?: URLSearchParams }) {
return (
<section>
<Loader k={k} form={query?.get('form') ?? ''} />
</section>
);
}
function Loader({ k, form }: { k: string; form: string }) {
const sp = useJson<Species>('species/' + k + '.json');
return <Async load={sp}>{(s) => <Entry key={(s.base ?? s.k) + ':' + (form || k)} k={s.base ?? s.k} initial={form || k} />}</Async>;
}
function Entry({ k, initial }: { k: string; initial: string }) {
const main = useJson<Species>('species/' + k + '.json');
const names = useJson<Names>('names.json');
const mv = useJson<Record<string, MoveRow>>('moves.json');
return <Async load={main}>{(m) => <Async load={names}>{(nm) => <Async load={mv}>{(mvs) => <Shell m={m} names={nm} moves={mvs} initial={initial} />}</Async>}</Async>}</Async>;
}
function FormPicker({ forms, sel, onPick, typeSelector }: { forms: FormRef[]; sel: string; onPick: (k: string) => void; typeSelector?: boolean }) {
if (typeSelector || forms.length <= 8) {
return (
<div className="tabs" role="tablist" aria-label={typeSelector ? 'Type' : 'Forms'}>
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
const abilitiesLoad = useJson<Record<string, AbilityRow>>('abilities.json');
const changesLoad = useJson<FormChanges>('form_changes.json');
const itemsLoad = useJson<ItemRow[]>('items.json');
const legendsLoad = useLegends();
const detailsRef = useRef<HTMLDivElement>(null);
const selected = forms.find((f) => f.k === sel);
const typeSelector = m.num === 493 || m.num === 773;
const pick = (key: string, scroll = false) => {
setSel(key);
window.history.replaceState(null, '', '#/pokedex/' + m.k + (key === m.k ? '' : '?form=' + encodeURIComponent(key)));
if (scroll) window.setTimeout(() => detailsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 50);
};
return (
<>
<Crumbs items={[['Home', '#/'], ['Pokédex', '#/pokedex'], [m.n]]} />
<h1>
{m.n} <span className="muted">#{m.num || '?'}</span>
</h1>
{selected && selected.k !== m.k && <p className="note"><strong>{selected.dn}</strong> · {selected.label} form selected</p>}
{forms.length > 1 && (
<>
{typeSelector && <h2>Type</h2>}
<FormPicker forms={forms} sel={sel} onPick={(key) => pick(key)} typeSelector={typeSelector} />
</>
)}
<Async load={abilitiesLoad}>{(abilities) => (
<Async load={itemsLoad}>{(items) => (
<FormOverview
speciesName={m.n}
forms={forms}
sel={sel}
onPick={(key) => pick(key, true)}
abilities={abilities}
names={names}
itemNames={Object.fromEntries(items.map((r) => [r.k, r.n]))}
moves={moves}
changes={changesLoad.status === 'ready' ? changesLoad.data : {}}
legends={legendsLoad.status === 'ready' ? legendsLoad.data.encounters : []}
/>
)}</Async>
)}</Async>
<div ref={detailsRef} id="form-details">
<Async load={cur}>{(s) => <View s={s} names={names} moves={moves} changes={changesLoad.status === 'ready' ? changesLoad.data[s.k] ?? [] : []} selectedForm={selected} />}</Async>
</div>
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
<table className="data-table encounter-table">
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
function View({ s, names, moves, changes, selectedForm }: { s: Species; names: Names; moves: Record<string, MoveRow>; changes: FormChange[]; selectedForm?: FormRef }) {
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
{wild && <p>Found in the wild in {places} {places === 1 ? 'location' : 'locations'}{regionOrder.length ? ' across ' + regionOrder.join(', ') : ''} (see below).</p>}
{s.evo_from.map((e, i) => <p key={'evo' + i}>Evolves from <SpeciesLink k={e.source ?? ''} names={names} />: <EvoText e={e} items={itemNames} />.</p>)}
{changes.map((c, i) => <p key={'change' + i}><ChangeText c={c} form={selectedForm ?? { k: s.k, label: s.dn, dn: s.dn, note: s.form_note }} speciesName={s.n} itemNames={itemNames} moves={moves} /></p>)}
{s.form === 'transformation' && <p>This is a battle-only transformation ({s.form_note}). It is not an independently obtainable Pokémon.</p>}
{megaOf.map((l, i) => (
<p key={'mo' + i}>
Mega Evolves from <SpeciesLink k={l.base} names={names} /> holding the <a href={'#/items/' + l.item}>{itemNames[l.item] ?? '…'}</a>.
</p>
))}
{myLegends.length > 0 && <p>Can be met as a {legendKind} Pokémon (see below).</p>}
{myLegends.length === 0 && otherForms.length > 0 && <p>This form cannot be met as a legendary or static Pokémon itself. Another form ({links(otherForms)}) can; open that form to see where.</p>}
{legends.status === 'ready' && myLegends.length === 0 && otherForms.length === 0 && !wild && s.evo_from.length === 0 && changes.length === 0 && s.form !== 'transformation' && (
<p>No obtainable route is documented for this form in the current patch data.</p>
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
<table className="data-table move-table">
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
