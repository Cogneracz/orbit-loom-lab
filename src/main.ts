import './style.css';
import { presets } from './presets.ts';
import { canonicalSearch, resolveState, type ResolvedState } from './state.ts';
import { loadTransit, type Scene } from './transit.ts';

const app = document.querySelector<HTMLDivElement>('#app')!;
app.innerHTML = `
  <main>
    <header><p class="eyebrow">A fictional transit illustration</p><h1>Orbit Loom</h1><p>Paused · Explore a pair of planets crossing a star at one chosen instant.</p></header>
    <section class="layout" aria-label="Transit exhibit">
      <div class="scene-panel">
        <svg id="scene" viewBox="0 0 640 440" role="img" aria-label="Projected star and two patterned planets">
          <defs>
            <pattern id="stripes" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="#ca8b5a"/><path d="M0 0L10 10M-5 5L5 15M5 -5L15 5" stroke="#342d37" stroke-width="3"/></pattern>
            <pattern id="dots" width="12" height="12" patternUnits="userSpaceOnUse"><rect width="12" height="12" fill="#7ac6bc"/><circle cx="6" cy="6" r="2.5" fill="#263942"/></pattern>
          </defs>
          <g id="disks"></g>
        </svg>
        <p class="legend"><span class="swatch stripes" aria-hidden="true"></span><span id="legend-first">Luma · stripes</span><span class="swatch dots" aria-hidden="true"></span><span id="legend-second">Neri · dots</span></p>
      </div>
      <div class="controls">
        <h2 id="system">Ember Reach</h2><p id="status">Paused · Loading computation…</p>
        <label for="preset">Fictional system</label><select id="preset" disabled>${presets.map((preset) => `<option value="${preset.id}">${preset.name}</option>`).join('')}</select>
        <p id="range-label"></p>
        <label for="time-range">Select instant</label><input id="time-range" type="range" step="any" disabled>
        <form id="direct-form" novalidate><label for="time-entry">Enter exact instant</label><div class="entry-row"><input id="time-entry" type="number" step="any" disabled><button id="apply-instant" type="submit" disabled>Apply instant</button></div></form>
        <div class="comparisons"><button id="crossing-instant" type="button" disabled></button><button id="clear-instant" type="button" disabled></button></div>
        <div id="results" aria-live="polite"><p id="instant"></p><p id="light"></p><p id="first-state"></p><p id="second-state"></p></div>
      </div>
    </section>
    <footer>Uniform stellar light and circular projected orbits are fictional illustrations, not astronomical measurements. Copy this page’s address to share the selected view.</footer>
  </main>`;

const get = <T extends Element = HTMLElement>(id: string) => document.getElementById(id) as unknown as T;
const presetInput = get<HTMLSelectElement>('preset');
const rangeInput = get<HTMLInputElement>('time-range');
const timeInput = get<HTMLInputElement>('time-entry');
const crossingButton = get<HTMLButtonElement>('crossing-instant');
const clearButton = get<HTMLButtonElement>('clear-instant');
let state = resolveState(new URL(location.href).searchParams);
let compute: Awaited<ReturnType<typeof loadTransit>>;

function render(next: ResolvedState, historyMode: 'replace' | 'push'): void {
  const scene = compute(next.time, [next.preset.planets[0].orbit, next.preset.planets[1].orbit]);
  state = next;
  history[historyMode === 'push' ? 'pushState' : 'replaceState'](null, '', canonicalSearch(new URL(location.href), next));
  get('system').textContent = next.preset.name;
  get('status').textContent = 'Paused';
  get('range-label').textContent = `Valid instant range: ${next.preset.min} to ${next.preset.max} fictional days (inclusive)`;
  get('instant').textContent = `Instant: ${next.time}`;
  get('light').textContent = `Relative light: ${scene.light}%`;
  presetInput.value = next.preset.id;
  rangeInput.min = String(next.preset.min);
  rangeInput.max = String(next.preset.max);
  rangeInput.value = String(next.time);
  rangeInput.setAttribute('aria-valuetext', `Instant: ${next.time} fictional days`);
  timeInput.min = String(next.preset.min);
  timeInput.max = String(next.preset.max);
  timeInput.value = String(next.time);
  crossingButton.textContent = `Known crossing · ${next.preset.crossingTime}`;
  clearButton.textContent = `Clear instant · ${next.preset.clearTime}`;
  get('legend-first').textContent = `${next.preset.planets[0].name} · stripes`;
  get('legend-second').textContent = `${next.preset.planets[1].name} · dots`;
  get('first-state').textContent = `${next.preset.planets[0].name}: ${scene.planets[0].state}`;
  get('second-state').textContent = `${next.preset.planets[1].name}: ${scene.planets[1].state}`;
  draw(scene);
}

function draw(scene: Scene): void {
  const disks = get<SVGGElement>('disks');
  const drawPlanet = (index: number) => {
    const planet = scene.planets[index];
    const x = 320 + planet.x * 64;
    const y = 220 - planet.y * 64;
    return `<circle data-planet="${index}" cx="${x}" cy="${y}" r="${planet.radius * 64}" fill="url(#${index === 0 ? 'stripes' : 'dots'})" stroke="#202833" stroke-width="3"/>`;
  };
  const star = '<circle cx="320" cy="220" r="64" fill="#f5d894" stroke="#a86d42" stroke-width="3"/>';
  disks.innerHTML = scene.planets.map((planet, index) => planet.z <= 0 ? drawPlanet(index) : '').join('') + star + scene.planets.map((planet, index) => planet.z > 0 ? drawPlanet(index) : '').join('');
}

function selectTime(raw: string, mode: 'replace' | 'push'): void {
  const search = new URLSearchParams({ preset: state.preset.id, time: raw });
  render(resolveState(search), mode);
}

loadTransit().then((kernel) => {
  compute = kernel;
  render(state, 'replace');
  for (const control of app.querySelectorAll<HTMLInputElement | HTMLSelectElement | HTMLButtonElement>('input, select, button')) control.disabled = false;
  presetInput.addEventListener('change', () => render(resolveState(new URLSearchParams({ preset: presetInput.value })), 'push'));
  rangeInput.addEventListener('input', () => selectTime(rangeInput.value, 'replace'));
  get<HTMLFormElement>('direct-form').addEventListener('submit', (event) => { event.preventDefault(); selectTime(timeInput.value, 'push'); });
  crossingButton.addEventListener('click', () => selectTime(String(state.preset.crossingTime), 'push'));
  clearButton.addEventListener('click', () => selectTime(String(state.preset.clearTime), 'push'));
  window.addEventListener('popstate', () => render(resolveState(new URL(location.href).searchParams), 'replace'));
}).catch(() => {
  get('status').textContent = 'Computation unavailable. Reload the page to try again.';
  get('results').textContent = 'Transit readings are unavailable.';
});
