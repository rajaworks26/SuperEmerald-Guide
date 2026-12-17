import type { Source } from '../types/data';

export function pretty(token: string | null | undefined, prefix: string): string {
  if (!token) return '-';
  const t = token.startsWith(prefix) ? token.slice(prefix.length) : token;
  return t
    .split('_')
    .filter((w) => w.length > 0)
    .map((w) => w.charAt(0) + w.slice(1).toLowerCase())
    .join(' ');
}

export function evoMethod(method: string | null): string {
  return pretty(method, 'EVO_');
}

export function genderText(r: number | null): string {
  if (r === null || r === undefined) return 'Unknown';
  if (r === 255) return 'Genderless';
  if (r === 0) return '100% male';
  if (r === 254) return '100% female';
  const female = Math.round((r / 255) * 100);
  return 'about ' + female + '% female / ' + (100 - female) + '% male';
}

export function sourceUrl(src: { file: string; line_start: number; line_end: number; commit: string }): string {
  return (
    'https://github.com/LiderMorti00/SuperEmerald/blob/' +
    src.commit + '/' + src.file + '#L' + src.line_start + '-L' + src.line_end
  );
}

export function sourceLabel(src: Pick<Source, 'file' | 'line_start' | 'line_end'>): string {
  return src.file + ':' + src.line_start + '-' + src.line_end;
}
