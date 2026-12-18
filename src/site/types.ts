export type SiteInfo = {
upstream_commit?: string | null;
upstream_commit_date?: string | null;
build_id?: string | null;
counts: {
species: number; official_species: number; forms: Record<string, number>; moves: number; abilities: number; maps: number; maps_with_tables: number; tables: number; tables_read: number;
records?: number; transformations?: number; places?: number; places_by_region?: Record<string, number>; maps_in_database?: number;
};
};
export type IndexRow = { k: string; n: string; dn: string; num: number; t: string[]; bst: number; o: number; f: string; g?: number | null; ab: string[]; ha: string[]; r: string[]; a: string[]; e: number; xt?: string[]; xab?: string[]; fm?: string[] };
export type Evo = { method: string | null; method_label: string; param: unknown; param_label: unknown; param_resolved: unknown; conditions: unknown; to?: string; source?: string };
export type Enc = { map: string; place: string | null; region: string | null; method: string; rod: string | null; tod: string; post: boolean; pct: number | null; min: number; max: number; slots: number[]; rate: number | null; label: string; src: string | null; read: boolean; why?: string; grp?: string | null; sub?: string };
export type Facility = { group: string | null; label: string | null; method: string; min: number; max: number };
export type AbilityRef = { k: string; n: string; d: string | null; hidden: boolean };
export type FormRef = { k: string; label: string; dn: string; note: string | null };
export type Species = {
k: string; n: string; dn: string; g?: number | null; num: number; official: boolean; form: string; form_note: string | null; base?: string; forms?: FormRef[];
t: string[]; types_source: string; s: Array<number | null>; bst: number; abilities: AbilityRef[]; catch: number | null; gender: unknown; egg: string[]; cat: string | null; desc: string | null;
evo_from: Evo[]; evo_to: Evo[]; family: string[]; lu: Array<[number, string]>; tm: string[]; enc: Enc[]; enc_unread: Enc[]; facility: Facility[]; acq: string[]; src: unknown;
};
export type MoveRow = { n: string; t: string; c: string; p: number; a: number; lu: number; tm: number };
export type MoveLearners = { lu: Array<[string, number]>; tm: string[] };
export type AbilityRow = { n: string; d: string | null; normal: string[]; hidden: string[] };
export type PlaceRow = { id: string; n: string; region: string; cat: string | null; sp: number; areas: number };
export type PlaceList = { regions: string[]; places: PlaceRow[] };
export type PlaceTable = { method: string; rod: string | null; tods: string[]; post: boolean; rate: number | null; rows: Array<{ k: string; min: number; max: number; pct: number | null; slots: number }> };
export type PlaceArea = { labels: string[]; tables: PlaceTable[] };
export type PlaceFile = { id: string; n: string; region: string; cat: string | null; summary: Array<{ k: string; m: string[]; post_only: boolean }>; areas: PlaceArea[] };
export type Names = Record<string, string>;
export type TmEntry = { place: string; sub: string; link: string | null; how: string; price: number | null; coins: number | null; note: string; npc: string };
export type TmRow = { id: string; kind: string; num: number; move: string; pp: number | null; regions: Array<{ region: string; entries: TmEntry[] }> };
