import type { Orbit } from './presets.ts';

export interface PlanetScene { x: number; y: number; z: number; radius: number; state: 'crossing' | 'clear' }
export interface Scene { planets: [PlanetScene, PlanetScene]; light: number }

declare global {
  interface Window {
    Go: new () => { importObject: WebAssembly.Imports; run(instance: WebAssembly.Instance): Promise<void> };
    orbitTransit: (input: string) => string;
    orbitTransitReady: () => void;
  }
}

function validPlanet(value: unknown): value is PlanetScene {
  if (typeof value !== 'object' || value === null) return false;
  const planet = value as Record<string, unknown>;
  return ['x', 'y', 'z', 'radius'].every((key) => typeof planet[key] === 'number' && Number.isFinite(planet[key])) && (planet.state === 'crossing' || planet.state === 'clear');
}

export async function loadTransit(): Promise<(time: number, orbits: readonly [Orbit, Orbit]) => Scene> {
  const base = new URL(import.meta.env.BASE_URL, document.baseURI);
  const script = document.createElement('script');
  script.src = new URL('wasm_exec.js', base).href;
  await new Promise<void>((resolve, reject) => {
    script.onload = () => resolve();
    script.onerror = () => reject(new Error('Computation runtime unavailable'));
    document.head.append(script);
  });
  const response = await fetch(new URL('transit.wasm', base));
  if (!response.ok) throw new Error('Computation module unavailable');
  const go = new window.Go();
  const bytes = await response.arrayBuffer();
  const { instance } = await WebAssembly.instantiate(bytes, go.importObject);
  let rejectReady!: (error: Error) => void;
  const ready = new Promise<void>((resolve, reject) => {
    rejectReady = reject;
    const timer = window.setTimeout(() => reject(new Error('Computation startup timed out')), 10000);
    window.orbitTransitReady = () => { window.clearTimeout(timer); resolve(); };
  });
  void go.run(instance).catch((error: Error) => rejectReady(error));
  await ready;
  return (time, orbits) => {
    const envelope: unknown = JSON.parse(window.orbitTransit(JSON.stringify({ time, orbits })));
    if (typeof envelope !== 'object' || envelope === null) throw new Error('Invalid computation response');
    const response = envelope as Record<string, unknown>;
    if (typeof response.error === 'string' && response.error) throw new Error(response.error);
    const scene = response.scene;
    if (typeof scene !== 'object' || scene === null) throw new Error('Invalid computation scene');
    const data = scene as Record<string, unknown>;
    if (!Array.isArray(data.planets) || data.planets.length !== 2 || !data.planets.every(validPlanet) || typeof data.light !== 'number' || !Number.isFinite(data.light) || data.light < 0 || data.light > 100) throw new Error('Invalid computation scene');
    return data as unknown as Scene;
  };
}
