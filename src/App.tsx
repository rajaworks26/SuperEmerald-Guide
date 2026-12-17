import { useEffect, useState } from 'react';

const SECTIONS = [
  'Pokédex', 'Locations', 'Items', 'TMs and HMs', 'Moves', 'Evolutions',
  'Legendaries', 'Gifts and Trades', 'Shops', 'Walkthrough',
  'Completion Tracker', 'About and Credits',
];

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

type Meta = { upstream_commit: string; upstream_commit_date?: string } | null;

export default function App() {
  const [theme, setTheme] = useState<string>(() => localStorage.getItem('se-theme') || 'light');
  const [route, setRoute] = useState(window.location.hash.slice(1) || '/');
  const [meta, setMeta] = useState<Meta>(null);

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

  const current = SECTIONS.find((s) => '/' + slug(s) === route);

  return (
    <div className="app">
      <header>
        <a href="#/" className="brand">Super Emerald Guide</a>
        <button onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')} aria-label="Toggle theme">
          {theme === 'dark' ? 'Light mode' : 'Dark mode'}
        </button>
      </header>
      <nav aria-label="Sections">
        {SECTIONS.map((s) => (
          <a key={s} href={'#/' + slug(s)}>{s}</a>
        ))}
      </nav>
      <main>
        {current ? (
          <section>
            <h1>{current}</h1>
            <p>No data yet. This section is not implemented; extraction from the Super Emerald source has not run.</p>
          </section>
        ) : (
          <section>
            <h1>Pokémon Super Emerald: unofficial guide</h1>
            <p>Work in progress. Game data will be extracted from the upstream source and shown with source references.</p>
          </section>
        )}
      </main>
      <footer>
        Unofficial fan-made guide. Upstream commit: {meta ? meta.upstream_commit.slice(0, 7) : 'not yet extracted'}
        {meta?.upstream_commit_date ? ' (' + meta.upstream_commit_date + ')' : ''}
      </footer>
    </div>
  );
}
