import { useEffect, useState } from 'react';
import type { Dataset } from './types/data';
import { PokedexDetail, PokedexList } from './pages/Pokedex';

const SECTIONS: Array<{ label: string; path: string }> = [
  { label: 'Pokédex', path: 'pokedex' },
  { label: 'Locations', path: 'locations' },
  { label: 'Items', path: 'items' },
  { label: 'TMs and HMs', path: 'tms-and-hms' },
  { label: 'Moves', path: 'moves' },
  { label: 'Evolutions', path: 'evolutions' },
  { label: 'Legendaries', path: 'legendaries' },
  { label: 'Gifts and Trades', path: 'gifts-and-trades' },
  { label: 'Shops', path: 'shops' },
  { label: 'Walkthrough', path: 'walkthrough' },
  { label: 'Completion Tracker', path: 'completion-tracker' },
  { label: 'About and Credits', path: 'about-and-credits' },
];

type Meta = { upstream_commit: string; upstream_commit_date?: string } | null;
type Load = { status: 'idle' | 'loading' | 'ready' | 'error'; data: Dataset | null; error: string };

export default function App() {
  const [theme, setTheme] = useState<string>(() => localStorage.getItem('se-theme') || 'light');
  const [route, setRoute] = useState(window.location.hash.slice(1) || '/');
  const [meta, setMeta] = useState<Meta>(null);
  const [load, setLoad] = useState<Load>({ status: 'idle', data: null, error: '' });

  const parts = route.split('/').filter((p) => p.length > 0);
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
    fetch(import.meta.env.BASE_URL + 'data/meta.json')
      .then((r) => (r.ok ? r.json() : null))
      .then(setMeta)
      .catch(() => setMeta(null));
  }, []);

  useEffect(() => {
    if (section !== 'pokedex' || load.status !== 'idle') return;
    setLoad({ status: 'loading', data: null, error: '' });
    fetch(import.meta.env.BASE_URL + 'data/pokemon.json')
      .then((r) => {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json() as Promise<Dataset>;
      })
      .then((d) => setLoad({ status: 'ready', data: d, error: '' }))
      .catch((e: unknown) =>
        setLoad({ status: 'error', data: null, error: e instanceof Error ? e.message : String(e) })
      );
  }, [section, load.status]);

  const current = SECTIONS.find((s) => s.path === section);

  let content;
  if (section === 'pokedex') {
    if (load.status === 'ready' && load.data) {
      content = detail ? <PokedexDetail data={load.data} id={detail} /> : <PokedexList data={load.data} />;
    } else if (load.status === 'error') {
      content = (
        <section>
          <h1>Pokédex</h1>
          <p role="alert">The species data could not be loaded ({load.error}).</p>
        </section>
      );
    } else {
      content = (
        <section>
          <h1>Pokédex</h1>
          <p role="status">Loading species data...</p>
        </section>
      );
    }
  } else if (section === 'about-and-credits') {
    content = (
      <section>
        <h1>About and Credits</h1>
        <p>
          This is an unofficial, fan-made guide. It is not affiliated with Nintendo, Game Freak, Creatures Inc. or The
          Pokémon Company.
        </p>
        <p>
          Game data is extracted from the{' '}
          <a href="https://github.com/LiderMorti00/SuperEmerald">Pokémon Super Emerald source</a> by LiderMorti00 and
          contributors, built on pokeemerald-expansion (Rom Hacking Hideout) and pokeemerald (pret). No ROMs or game
          graphics are distributed here.
        </p>
        <p>
          Upstream commit: {meta ? meta.upstream_commit : 'unknown'}. Only species data is extracted so far; every other
          section is not implemented yet.
        </p>
      </section>
    );
  } else if (current) {
    content = (
      <section>
        <h1>{current.label}</h1>
        <p>No data yet. This section is not implemented; extraction for it has not been built.</p>
      </section>
    );
  } else {
    content = (
      <section>
        <h1>Pokémon Super Emerald: unofficial guide</h1>
        <p>
          Work in progress. The <a href="#/pokedex">Pokédex</a> is the first section with real data, extracted from the
          upstream source with source references on every record.
        </p>
      </section>
    );
  }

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
        Unofficial fan-made guide. Upstream commit: {meta ? meta.upstream_commit.slice(0, 7) : 'not yet extracted'}
        {meta?.upstream_commit_date ? ' (' + meta.upstream_commit_date + ')' : ''}
      </footer>
    </div>
  );
}
