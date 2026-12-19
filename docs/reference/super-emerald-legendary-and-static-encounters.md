# Pokémon Super Emerald — Legendary and static encounters

Game source: [31379fda](https://github.com/LiderMorti00/SuperEmerald/commit/31379fda16f7a9fff5745c270c170393da187b9f) on master. Locations, levels and event gates come from the game source. An empty requirement cell records the location and level only. Coordinates are zero-based.

Species with several encounters can have more than one row. The Birth Island and Navel Rock map variants are included for reference. Lilycove is the confirmed ticket route in the Hoenn ferry script. This list covers fixed wild battles, trigger-based encounters and roaming legendaries. Gifts, eggs, trades, ordinary encounters and repeatable Honey Tree encounters are outside its scope.

## Hoenn

| Pokémon | Lv. | Location | Trigger or requirement | Source |
|---|---:|---|---|---|
| Deoxys (Normal Forme) | 75 | Birth Island | Aurora Ticket from Prof. Cozmo after the Hoenn League. Sail from Lilycove and solve the triangle puzzle. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/BirthIsland_Exterior/scripts.inc#L83) |
| Diancie | 70 | Granite Cave B2F | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L487) |
| Electrode | 30 | Aqua Hideout B1F | Interact with the item-ball mimic. 2 event objects at (16, 9), (16, 10). | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/AquaHideout_B1F/scripts.inc#L32) |
| Groudon | 75 | Terra Cave, inner chamber | After the Hoenn League, ask the Weather Institute about the current drought. Terra Cave moves. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/TerraCave_End/scripts.inc#L36) |
| Jirachi | 70 | Meteor Falls 1F, first room | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L415) |
| Kecleon | 30 | Route 119 | Use the Devon Scope on the invisible Pokémon. 2 event objects at (31, 6), (25, 15). | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/kecleon.inc#L74) |
| Kecleon | 30 | Route 120 | Steven’s Devon Scope demonstration. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/Route120/scripts.inc#L197) |
| Kecleon | 30 | Route 120 | Use the Devon Scope on the invisible Pokémon. 5 event objects at (20, 11), (27, 2), (4, 77), (7, 51), (19, 48). | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/kecleon.inc#L74) |
| Kyogre | 75 | Marine Cave, inner chamber | After the Hoenn League, ask the Weather Institute about the current downpour. Marine Cave moves. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/MarineCave_End/scripts.inc#L36) |
| Latias | 75 | Southern Island | Eon Ticket. Appears here if you chose blue (Latios roams). Holds Latiasite. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/SouthernIsland_Interior/scripts.inc#L109) |
| Latios | 75 | Southern Island | Eon Ticket. Appears here if you chose red (Latias roams). Holds Latiosite. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/SouthernIsland_Interior/scripts.inc#L105) |
| Lunala | 75 | Navel Rock lower chamber (Lilycove map) | Mystic Ticket from Wally. Both map variants share their encounter outcome. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_navel_rock.inc#L115) |
| Mew | 75 | Faraway Island | Old Sea Map from Mr. Briney after the Hoenn League. Sail from Lilycove. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/FarawayIsland_Interior/scripts.inc#L130) |
| Rayquaza | 70 | Sky Pillar summit | Return to the summit after resolving the Sootopolis crisis. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/SkyPillar_Top/scripts.inc#L49) |
| Regice | 75 | Island Cave | Open the Sealed Chamber, then solve the Island Cave puzzle. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/IslandCave/scripts.inc#L98) |
| Regirock | 75 | Desert Ruins | Open the Sealed Chamber, then solve the Desert Ruins puzzle. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/DesertRuins/scripts.inc#L65) |
| Registeel | 75 | Ancient Tomb | Open the Sealed Chamber, then solve the Ancient Tomb puzzle. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/AncientTomb/scripts.inc#L65) |
| Solgaleo | 75 | Navel Rock summit (Lilycove map) | Mystic Ticket from Wally. Both map variants share their encounter outcome. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_navel_rock.inc#L69) |
| Sudowoodo | 40 | Battle Frontier, southeast | Use the Wailmer Pail on the tree. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/BattleFrontier_OutsideEast/scripts.inc#L129) |
| Volcanion | 70 | Fiery Path | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L523) |
| Voltorb | 25 | New Mauville | Interact with the item-ball mimic. 3 event objects at (25, 18), (6, 11), (13, 10). | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/NewMauville_Inside/scripts.inc#L179) |
| Xerneas | 70 | Route 120 | After the Hoenn League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L433) |
| Yveltal | 70 | Mt. Pyre summit | After the Hoenn League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L451) |
| Zygarde | 70 | Desert Underpass | After the Hoenn League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L469) |

## Johto

| Pokémon | Lv. | Location | Trigger or requirement | Source |
|---|---:|---|---|---|
| Celebi | 70 | Ilex Forest | Bring the GS Ball from the Ruins of Alph to the Ilex Forest shrine. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/IlexForest_hns/scripts.inc#L81) |
| Chien-Pao | 70 | Ice Path B2F | After the Johto League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L631) |
| Chi-Yu | 70 | Burned Tower B1F | After the Johto League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L667) |
| Fezandipiti | 70 | National Park | After the Johto League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L721) |
| Hoopa | 70 | Embedded Tower | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L505) |
| Ho-Oh | 70 | Bell Tower roof, Ecruteak City | Bring Morty’s Rainbow Wing to the roof of Bell Tower. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_johto.inc#L1113) |
| Iron Boulder | 70 | Dark Cave, northern side | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L775) |
| Iron Crown | 70 | Glitter Lighthouse, Olivine City | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L793) |
| Iron Leaves | 70 | Route 36 | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L757) |
| Koraidon | 70 | Mt. Mortar 1F, northern chamber | After the Johto League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L541) |
| Lapras | 20 | Union Cave B2F | Interact with the overworld Lapras in the lowest part of Union Cave. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/UnionCave_B2F_hns/scripts.inc#L70) |
| Lugia | 70 | Whirl Islands, Lugia chamber | Bring Jasmine’s Silver Wing to the deepest part of Whirl Islands. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_johto.inc#L1080) |
| Miraidon | 70 | Dragon's Den | After the Johto League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L559) |
| Moltres | 75 | Mt. Silver 1F, Moltres chamber | After the Johto League. Shares a defeat flag with the Mt. Ember encounter. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/MtEmber_Summit_Frlg/scripts.inc#L32) |
| Munkidori | 70 | Ruins of Alph | After the Johto League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L703) |
| Okidogi | 70 | Route 47 | After the Johto League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L685) |
| Pecharunt | 70 | Bellchime Trail, Ecruteak City | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L595) |
| Raging Bolt | 70 | Route 44 | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L811) |
| Suicune | 60 | Bell Tower 1F, Ecruteak City | Release the beasts in Burned Tower, then visit Bell Tower 1F. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_johto.inc#L1146) |
| Terapagos | 70 | Mt. Silver 3F | After the Johto League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L577) |
| Ting-Lu | 70 | Union Cave B1F | After the Johto League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L613) |
| Walking Wake | 70 | Lake of Rage | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L739) |
| Wo-Chien | 70 | Ilex Forest | After the Johto League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L649) |

## Kanto

| Pokémon | Lv. | Location | Trigger or requirement | Source |
|---|---:|---|---|---|
| Articuno | 75 | Seafoam Islands B4F |  | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/SeafoamIslands_B4F_Frlg/scripts.inc#L157) |
| Cobalion | 70 | Rock Tunnel B1F | After becoming Kanto Champion. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L253) |
| Deoxys | 30 | Birth Island (Kanto map variant) | Aurora Ticket. Separate Kanto map and level in the source. Access via the current ferry menu was not play-tested. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/BirthIsland_Exterior_Frlg/scripts.inc#L80) |
| Electrode | 64 | Power Plant | Interact with the item-ball mimic. 2 event objects at (36, 5), (30, 38). | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/PowerPlant_Frlg/scripts.inc#L95) |
| Gouging Fire | 70 | Route 28 | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L829) |
| Keldeo | 70 | Route 25 | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L217) |
| Kyurem | 70 | Seafoam Islands B4F | After becoming Kanto Champion. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L397) |
| Landorus | 70 | Diglett's Cave B1F | After becoming Kanto Champion. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L343) |
| Lunala | 75 | Navel Rock lower chamber (Kanto map variant) | Mystic Ticket from Wally. Both map variants share their encounter outcome. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_navel_rock.inc#L115) |
| Marowak | 30 | Pokémon Tower 6F | Story battle. The ghost cannot be caught. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/PokemonTower_6F_Frlg/scripts.inc#L8) |
| Meloetta | 70 | Route 14 | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L235) |
| Mewtwo | 75 | Cerulean Cave B1F | Cerulean Cave is gated by Kanto progression. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/CeruleanCave_B1F_Frlg/scripts.inc#L35) |
| Reshiram | 70 | Indigo Plateau Victory Road B2F | Post-League static in the shared Indigo Plateau map area. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L361) |
| Solgaleo | 75 | Navel Rock summit (Kanto map variant) | Mystic Ticket from Wally. Both map variants share their encounter outcome. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_navel_rock.inc#L69) |
| Terrakion | 70 | Cerulean Cave 2F | After becoming Kanto Champion. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L271) |
| Thundurus | 70 | Power Plant | After becoming Kanto Champion. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L325) |
| Tornadus | 70 | Route 9 | After becoming Kanto Champion. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L307) |
| Victini | 70 | Pokémon Mansion Hotel B1F, Cinnabar Island | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L199) |
| Virizion | 70 | Viridian Forest | After becoming Kanto Champion. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L289) |
| Zapdos | 75 | Power Plant |  | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/PowerPlant_Frlg/scripts.inc#L38) |
| Zekrom | 70 | Route 10 | After becoming Kanto Champion. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L379) |

## Sevii Islands

| Pokémon | Lv. | Location | Trigger or requirement | Source |
|---|---:|---|---|---|
| Blacephalon | 75 | Mt. Ember summit, One Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1031) |
| Buzzwole | 70 | Pattern Bush, Six Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1193) |
| Celesteela | 70 | Water Path, Six Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1265) |
| Cosmog | 70 | Ruin Valley, Six Island | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1301) |
| Guzzlord | 70 | Sevault Canyon, Seven Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1355) |
| Kartana | 70 | Berry Forest, Three Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1175) |
| Magearna | 70 | Five Isle Meadow, Five Island | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1247) |
| Marshadow | 70 | Kindle Road, One Island | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1049) |
| Naganadel | 70 | Canyon Entrance, Seven Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1427) |
| Necrozma | 70 | Ruin Valley, Six Island | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1319) |
| Nihilego | 70 | Cape Brink, Two Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1085) |
| Pheromosa | 70 | Pattern Bush, Six Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1211) |
| Poipole | 70 | Treasure Beach, One Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1103) |
| Stakataka | 70 | Sevault Canyon, Seven Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1337) |
| Tapu Bulu | 70 | Berry Forest, Three Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1157) |
| Tapu Fini | 70 | Treasure Beach, One Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1067) |
| Tapu Koko | 70 | Kindle Road, One Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1139) |
| Tapu Lele | 70 | Memorial Pillar, Five Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1121) |
| Type: Null | 70 | Canyon Entrance, Seven Island | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1391) |
| Xurkitree | 70 | Water Path, Six Island | Complete the four Sevii trials and report back to Burnet. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1283) |
| Zeraora | 70 | Five Isle Meadow, Five Island | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1229) |

## Sinnoh

| Pokémon | Lv. | Location | Trigger or requirement | Source |
|---|---:|---|---|---|
| Arceus | 80 | Hall of Origin | After the Sinnoh League, interact with the altar at Spear Pillar to open the stairs. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/HallOfOrigin_sinnoh/scripts.inc#L13) |
| Galarian Articuno | 70 | Pal Park | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/PalPark_sinnoh/scripts.inc#L19) |
| Azelf | 65 | Valor Cavern, Lake Valor |  | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/LakeValor_Cavern_sinnoh/scripts.inc#L11) |
| Calyrex | 70 | Floaroma Meadow | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L973) |
| Darkrai | 70 | Newmoon Island forest | Take the sailor at Canalave City to Newmoon Island. The option uses the Hoenn Champion flag. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/NewmoonIsland_Forest_sinnoh/scripts.inc#L12) |
| Dialga | 70 | Spear Pillar |  | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/SpearPillar_sinnoh/scripts.inc#L11) |
| Drifloon | 45 | Valley Windworks | Interact with the overworld Drifloon. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/ValleyWindworks_sinnoh/scripts.inc#L11) |
| Enamorus | 70 | Route 224 | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L991) |
| Eternatus | 70 | Wayward Cave B1F | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L883) |
| Giratina | 70 | Turnback Cave, Giratina chamber |  | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/TurnbackCave_GiratinaRoom_sinnoh/scripts.inc#L12) |
| Glastrier | 70 | Route 217 | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L937) |
| Heatran | 70 | Stark Mountain, inner chamber |  | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/StarkMountain_Room3_sinnoh/scripts.inc#L11) |
| Kubfu | 70 | Route 225 | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L901) |
| Manaphy | 70 | Route 230 | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1009) |
| Melmetal | 70 | Fuego Ironworks, interior | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1409) |
| Meltan | 70 | Fuego Ironworks, interior | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L1373) |
| Galarian Moltres | 70 | Pal Park | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/PalPark_sinnoh/scripts.inc#L55) |
| Palkia | 70 | Spear Pillar |  | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/SpearPillar_sinnoh/scripts.inc#L35) |
| Regidrago | 70 | Rock Peak Ruins | After the Sinnoh League. The object flag retains the old Regirock name. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/RockPeakRuins_sinnoh/scripts.inc#L12) |
| Regieleki | 70 | Iron Ruins | After the Sinnoh League. The object flag retains the old Registeel name. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/IronRuins_sinnoh/scripts.inc#L12) |
| Regigigas | 70 | Snowpoint Temple B5F | Reach the bottom floor of Snowpoint Temple. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/SnowpointTemple_B5F_sinnoh/scripts.inc#L12) |
| Rotom | 50 | Old Chateau 2F | Interact with the TV after becoming Hoenn Champion. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/OldChateau_2F_sinnoh/scripts.inc#L34) |
| Shaymin | 65 | Route 224 | Found directly on Route 224. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/Route224_sinnoh/scripts.inc#L185) |
| Spectrier | 70 | Lost Tower 5F | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L955) |
| Spiritomb | 50 | Route 209 | Use an Odd Keystone at Hallowed Tower after becoming Hoenn Champion. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/Route209_sinnoh/scripts.inc#L287) |
| Uxie | 65 | Acuity Cavern, Lake Acuity |  | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/LakeAcuity_Cavern_sinnoh/scripts.inc#L12) |
| Zacian | 70 | Eterna Forest | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L847) |
| Zamazenta | 70 | Iron Island B2F, left side | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L865) |
| Galarian Zapdos | 70 | Pal Park | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/PalPark_sinnoh/scripts.inc#L37) |
| Zarude | 70 | Route 229 | After the Sinnoh League. | [Script](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_dexfill.inc#L919) |

## Roaming legendaries

| Pokémon | Lv. | Region | How to release it | Source |
|---|---:|---|---|---|
| Latias | 75 | Hoenn | Choose red in the television report after beating the Hoenn League. Latios is the Southern Island encounter in this branch. | [Source](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/src/roamer.c#L312) |
| Latios | 75 | Hoenn | Choose blue in the television report after beating the Hoenn League. Latias is the Southern Island encounter in this branch. | [Source](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/src/roamer.c#L312) |
| Raikou | 60 | Johto | Release the beasts in the Burned Tower basement. | [Source](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/src/roamer.c#L460) |
| Entei | 60 | Johto | Release the beasts in the Burned Tower basement. | [Source](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/src/roamer.c#L460) |
| Mesprit | 65 | Sinnoh | Interact with Mesprit in Verity Cavern at Lake Verity. | [Source](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_sinnoh_roamers.inc#L1) |
| Cresselia | 65 | Sinnoh | Sail from Canalave to Fullmoon Island and interact with Cresselia. | [Source](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_sinnoh_roamers.inc#L15) |

## Implementation checks for the guide

- Regice at Island Cave (Hoenn) is the mapped encounter. The script for a second Regice in Iceberg Ruins has no encounter object in this build. [Iceberg Ruins map](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/maps/IcebergRuins_sinnoh/map.json)
- Regieleki and Regidrago are level 70 in Iron Ruins and Rock Peak Ruins. Regigigas is level 70 in Snowpoint Temple. Older shared level-75 scripts for these three are not assigned to a map encounter. [Older shared scripts](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/data/scripts/se_postgame.inc#L433)
- The post-league unlocks for the expanded roster are in [SE_ShouldHideLegend](https://github.com/LiderMorti00/SuperEmerald/blob/31379fda16f7a9fff5745c270c170393da187b9f/src/se_zquest.c#L239). The Sevii expedition is handled before regional League checks.
- The public guide repository currently pins an earlier game commit. Use the commit above when publishing the tables. [Guide upstream pin](https://github.com/rajaworks26/SuperEmerald-Guide/blob/804476b113510e25e44cd4c327891475b7fedf51/upstream.lock)