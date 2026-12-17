import type { SiteInfo } from '../site/types';

export default function Home({ info }: { info: SiteInfo | null }) {
  const c = info?.counts;
  const cards: Array<[string, string, string]> = [
    ['Pokédex', '#/pokedex', c ? c.species + ' Pokémon and forms (' + c.official_species + ' in the creator Pokédex)' : 'Stats, abilities, evolutions, learnsets and wild locations'],
    ['Locations', '#/locations', c ? c.maps + ' maps, ' + c.maps_with_tables + ' with wild encounter tables' : 'Hoenn, Kanto, Sevii Islands, Johto and Sinnoh'],
    ['Moves', '#/moves', c ? c.moves + ' moves with learner lists' : 'Moves with learner lists'],
    ['Abilities', '#/abilities', c ? c.abilities + ' abilities with their Pokémon' : 'Abilities with their Pokémon'],
  ];
  return (
    <section>
      <h1>Pokémon Super Emerald: unofficial guide</h1>
      <p>
        Searchable data for the Super Emerald ROM hack, taken from the creator&apos;s own Pokédex generator and our extraction of the game source at one pinned upstream commit.
      </p>
      <div className="grid">
        {cards.map(([t, h, d]) => (
          <a key={t} className="card cardlink" href={h}>
            <strong>{t}</strong>
            <span className="muted">{d}</span>
          </a>
        ))}
      </div>
      <h2>What is documented</h2>
      <ul>
        <li>Stats, types, abilities, descriptions, evolutions, level-up and teachable moves from the creator&apos;s Pokédex.</li>
        <li>Wild encounter tables with slot percentages, levels, rods, time of day and the post-League tables.</li>
        <li>Battle-only transformations are labelled and are not presented as separate catchable Pokémon.</li>
      </ul>
      <h2>Not documented yet</h2>
      <p>Items, shops, gifts, trades, trainers, static encounters, eggs and story progression. A Pokémon without a listed source has undocumented acquisition, which does not mean it cannot be obtained.</p>
      {info && (
        <p className="muted">
          Data version: Pokédex build {info.build_id ?? 'unknown'}, upstream commit {info.upstream_commit ? info.upstream_commit.slice(0, 10) : 'unknown'}
          {info.upstream_commit_date ? ' (' + info.upstream_commit_date + ')' : ''}.
        </p>
      )}
    </section>
  );
}
