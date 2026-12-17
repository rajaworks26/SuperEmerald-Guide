export type Evo = {
  method: string | null;
  param: string | null;
  param_resolved?: number;
  target: string | null;
  conditions_raw?: string | null;
  raw?: string;
};

export type Source = {
  file: string;
  line_start: number;
  line_end: number;
  commit: string;
};

export type Species = {
  id: string;
  name: string | null;
  natDexNum: string | null;
  natDexNumber: number | null;
  family_file_generation: number;
  stats: Record<string, number | null>;
  bst: number | null;
  types: string[];
  abilities: string[];
  catchRate: number | null;
  genderRatio: number | null;
  eggGroups: string[];
  evolutions: Evo[];
  obtainability: string;
  missing_fields: string[];
  source: Source;
  alias?: { macro: string; defined_at: Source & { line_start: number; line_end: number } | { file: string; line_start: number; line_end: number } };
};

export type Dataset = {
  upstream_commit: string;
  count: number;
  species: Species[];
};
