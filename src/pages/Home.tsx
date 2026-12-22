import { useJson } from '../site/data';
import type { AbilityRow, IndexRow, ItemRow, LegendData, MoveRow, PlaceList, ShopList, SiteInfo, TmRow } from '../site/types';

export default function Home({ info }: { info: SiteInfo | null }) {
  void info;
  const dex = useJson<IndexRow[]>('species_index.json');
  const places = useJson<PlaceList>('places.json');
  const moves = useJson<Record<string, MoveRow>>('moves.json');
  const abilities = useJson<Record<string, AbilityRow>>('abilities.json');
  const items = useJson<ItemRow[]>('items.json');
  const tms = useJson<TmRow[]>('tms.json');
  const legends = useJson<LegendData>('legendaries.json');
  const shops = useJson<ShopList>('shops.json');
  const n = (v: number | null, one: string, many: string): string => (v === null ? '' : v.toLocaleString('en-US') + ' ' + (v === 1 ? one : many));
  const cards: Array<[string, string, string, string]> = [
    ['Pokédex', '#/pokedex', n(dex.status === 'ready' ? dex.data.length : null, 'Pokémon', 'Pokémon'), 'Stats, forms, abilities, evolutions, moves and where to find each Pokémon.'],
    ['Locations', '#/locations', n(places.status === 'ready' ? places.data.places.length : null, 'location', 'locations'), 'Wild Pokémon, encounter chances, levels and special encounter places across all five regions.'],
    ['Moves', '#/moves', n(moves.status === 'ready' ? Object.keys(moves.data).length : null, 'move', 'moves'), 'Power, accuracy and every Pokémon that can learn each move.'],
    ['Abilities', '#/abilities', n(abilities.status === 'ready' ? Object.keys(abilities.data).length : null, 'ability', 'abilities'), 'What each ability does and which Pokémon can have it.'],
    ['Items', '#/items', n(items.status === 'ready' ? items.data.length : null, 'item', 'items'), 'Where to find each item, including Mega Stones, evolution items and berries.'],
    ['TMs and HMs', '#/tms-and-hms', tms.status === 'ready' ? tms.data.filter((r) => r.kind === 'TM').length + ' TMs · ' + tms.data.filter((r) => r.kind === 'HM').length + ' HMs' : '', 'Where to get every machine and what it teaches.'],
    ['Legendaries', '#/legendaries', n(legends.status === 'ready' ? legends.data.encounters.length : null, 'encounter', 'encounters'), 'Legendary, mythical, static and roaming Pokémon, with what you need to meet them.'],
    ['Shops', '#/shops', n(shops.status === 'ready' ? shops.data.shops.length : null, 'shop', 'shops'), 'What every Poké Mart and shop sells, and what unlocks new stock.'],
  ];
  return (
    <section>
      <div className="hero">
        <h1>Pokémon Super Emerald Guide</h1>
        <p>
          A player-focused guide to the adventure across Hoenn, Kanto, the Sevii Islands, Johto and Sinnoh. Look up any Pokémon, find where it lives, and plan your next step.
        </p>
      </div>
      <div className="grid">
        {cards.map(([t, h, c, d]) => (
          <a key={t} className="card cardlink" href={h}>
            <strong>{t}</strong>
            {c && <span className="count">{c}</span>}
            <span className="muted">{d}</span>
          </a>
        ))}
      </div>
      <p className="muted">An unofficial, fan-made guide. See About and Credits for the project and its sources.</p>
    </section>
  );
}
