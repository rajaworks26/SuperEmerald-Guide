import { useEffect, useState } from 'react';
import { useJson } from './site/data';
import type { SiteInfo } from './site/types';
import Home from './pages/Home';
import PokedexPage from './pages/PokedexPage';
import PokemonPage from './pages/PokemonPage';
import { LocationPage, LocationsPage } from './pages/LocationPages';
import { AbilitiesPage, AbilityPage, MovePage, MovesPage } from './pages/MoveAbilityPages';
import { TmsPage } from './pages/TmPages';
import { ItemPage, ItemsPage, PlaceItems } from './pages/ItemPages';
import { ShopPage, ShopsPage } from './pages/ShopPages';
import { LegendariesPage, PlaceEncounters } from './pages/LegendaryPages';

const SECTIONS: Array<{ label: string; path: string }> = [
{ label: 'Pokédex', path: 'pokedex' },
{ label: 'Locations', path: 'locations' },
{ label: 'Moves', path: 'moves' },
{ label: 'Abilities', path: 'abilities' },
{ label: 'Items', path: 'items' },
{ label: 'TMs and HMs', path: 'tms-and-hms' },
{ label: 'Evolutions', path: 'evolutions' },
{ label: 'Legendaries', path: 'legendaries' },
{ label: 'Gifts and Trades', path: 'gifts-and-trades' },
{ label: 'Shops', path: 'shops' },
{ label: 'Walkthrough', path: 'walkthrough' },
{ label: 'Completion Tracker', path: 'completion-tracker' },
{ label: 'About and Credits', path: 'about-and-credits' },
];

export default function App() {
const [theme, setTheme] = useState<string>(() => localStorage.getItem('se-theme') || 'light');
const [route, setRoute] = useState(window.location.hash.slice(1) || '/');
const info = useJson<SiteInfo>('index.json');
const meta = info.status === 'ready' ? info.data : null;

const [pathPart, queryPart] = route.split('?');
const query = new URLSearchParams(queryPart || '');
const parts = (pathPart || '/').split('/').filter((p) => p.length > 0);
const section = parts[0] ?? '';
const detail = parts[1] ?? '';

useEffect(() => {
document.documentElement.dataset.theme = theme;
localStorage.setItem('se-theme', theme);
}, [theme]);

useEffect(() => {
const on = () => setRoute(window.location.hash.slice(1) || '/');
window.addEventListener('hashchange', on);
return () => window.removeEventListener('hashchange', on);
}, []);

useEffect(() => {
window.scrollTo(0, 0);
}, [pathPart]);

const current = SECTIONS.find((s) => s.path === section);
let content;
if (section === 'pokedex') content = detail ? <PokemonPage key={detail} k={detail} /> : <PokedexPage key={route} query={query} />;
else if (section === 'locations') content = detail ? (
<>
<LocationPage key={detail} id={detail} />
<PlaceItems key={'items-' + detail} id={detail} />
<PlaceEncounters key={'lg-' + detail} id={detail} />
</>
) : <LocationsPage key={route} query={query} />;
else if (section === 'moves') content = detail ? <MovePage key={detail} k={detail} /> : <MovesPage key={route} query={query} />;
else if (section === 'abilities') content = detail ? <AbilityPage key={detail} k={detail} /> : <AbilitiesPage key={route} query={query} />;
else if (section === 'items') content = detail ? <ItemPage key={detail} k={detail} /> : <ItemsPage key={route} query={query} />;
else if (section === 'shops') content = detail ? <ShopPage key={detail} id={detail} /> : <ShopsPage key={route} query={query} />;
else if (section === 'legendaries') content = <LegendariesPage key={route} query={query} />;
else if (section === 'tms-and-hms') content = <TmsPage key={route} query={query} />;
else if (section === 'about-and-credits') {
content = (
<section>
<h1>About and Credits</h1>
<p>This is an unofficial, fan-made guide. It is not affiliated with Nintendo, Game Freak, Creatures Inc. or The Pokémon Company.</p>
<p>
Pokémon Super Emerald is created by LiderMorti00 and contributors. The official project is at{' '}
<a href="https://github.com/LiderMorti00/SuperEmerald">github.com/LiderMorti00/SuperEmerald</a>, built on pokeemerald-expansion (Rom Hacking Hideout) and pokeemerald (pret).
</p>
<p>The Pokédex data comes from the creator&apos;s own generator (tools/sfr/se/gen_docs.py) run on a pinned upstream commit, supplemented by our extraction of the game source for encounters, locations, evolutions, items and shops. No ROMs or game graphics are distributed here, so there are no sprites.</p>
<p>
Data version: Pokédex build {meta?.build_id ?? 'unknown'}, upstream commit {meta?.upstream_commit ?? 'unknown'}
{meta?.upstream_commit_date ? ' (' + meta.upstream_commit_date + ')' : ''}.
</p>
<p>The legendary and static encounter list was compiled by the creator of Super Emerald, LiderMorti00, and checked against the game source.</p>
<p>Gifts, trades, trainers and story progression are not documented yet.</p>
</section>
);
} else if (current) {
content = (
<section>
<h1>{current.label}</h1>
<p>This section is not implemented yet. Its data has not been extracted.</p>
</section>
);
} else content = <Home info={meta} />;

return (
<div className="app">
<header>
<a href="#/" className="brand">
Super Emerald Guide
</a>
<button onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')} aria-label="Toggle theme">
{theme === 'dark' ? 'Light mode' : 'Dark mode'}
</button>
</header>
<nav aria-label="Sections">
{SECTIONS.map((s) => (
<a key={s.path} href={'#/' + s.path} aria-current={s.path === section ? 'page' : undefined}>
{s.label}
</a>
))}
</nav>
<main>{content}</main>
<footer>
Unofficial fan-made guide. Pokédex build {meta?.build_id ?? 'unknown'}, upstream commit {meta?.upstream_commit ? meta.upstream_commit.slice(0, 7) : 'unknown'}
{meta?.upstream_commit_date ? ' (' + meta.upstream_commit_date + ')' : ''}. Super Emerald by LiderMorti00: <a href="https://github.com/LiderMorti00/SuperEmerald">official project</a>.
</footer>
</div>
);
}
