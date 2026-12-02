import { presets, type Preset } from './presets.ts';

export interface ResolvedState { preset: Preset; time: number }

const decimal = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;

export function resolveState(search: URLSearchParams): ResolvedState {
  const preset = presets.find((item) => item.id === search.get('preset')) ?? presets[0];
  const rawTime = search.get('time');
  const numeric = rawTime !== null && decimal.test(rawTime) ? Number(rawTime) : NaN;
  const time = Number.isFinite(numeric) ? Math.min(preset.max, Math.max(preset.min, numeric)) : preset.defaultTime;
  return { preset, time: Object.is(time, -0) ? 0 : time };
}

export function canonicalSearch(url: URL, state: ResolvedState): URL {
  const result = new URL(url);
  result.searchParams.set('preset', state.preset.id);
  result.searchParams.set('time', String(state.time));
  return result;
}
