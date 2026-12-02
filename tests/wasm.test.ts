import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInThisContext } from 'node:vm';

// Covers REQ-003, REQ-005, REQ-009, AC-004, AC-006, AC-013.
test('real compiled Go bridge computes scenes and survives invalid requests', async () => {
  runInThisContext(readFileSync('public/wasm_exec.js', 'utf8'));
  const ready = new Promise<void>((resolve) => Object.assign(globalThis, { orbitTransitReady: resolve }));
  const Go = (globalThis as unknown as { Go: new () => { importObject: WebAssembly.Imports; run(instance: WebAssembly.Instance): Promise<void> } }).Go;
  const go = new Go();
  const { instance } = await WebAssembly.instantiate(readFileSync('public/transit.wasm'), go.importObject);
  void go.run(instance);
  await ready;
  const bridge = (globalThis as unknown as { orbitTransit: (input: string) => string }).orbitTransit;
  const orbits = [
    { axis: 3, period: 12, epoch: 0, impact: 0.12, radius: 0.22 },
    { axis: 4, period: 18, epoch: 0.2, impact: 0.2, radius: 0.15 }
  ];
  const crossing = JSON.parse(bridge(JSON.stringify({ time: 0, orbits })));
  assert.equal(crossing.scene.planets[0].state, 'crossing');
  assert.ok(crossing.scene.light < 100);
  for (const input of ['{', '{}', JSON.stringify({ time: 0, orbits: [{}] }), JSON.stringify({ time: 0, orbits: [{}, {}] }), JSON.stringify({ time: 0, orbits: [{ ...orbits[0], period: 0 }, orbits[1]] })]) {
    const refused = JSON.parse(bridge(input));
    assert.equal(typeof refused.error, 'string');
    assert.ok(refused.error);
    assert.equal(refused.scene, undefined);
  }
  const clear = JSON.parse(bridge(JSON.stringify({ time: 3, orbits })));
  assert.equal(clear.scene.light, 100);
  const tripleRequest = JSON.stringify({ time: 1, orbits: [
    { axis: 2, period: 12, epoch: 0, impact: 0, radius: 1 },
    { axis: 1, period: 12, epoch: 0, impact: 1, radius: 1 }
  ] });
  const triple = JSON.parse(bridge(tripleRequest));
  assert.ok(Math.abs(triple.scene.light - 100 * (1 / 6 + Math.sqrt(3) / (2 * Math.PI))) <= 0.001);
  assert.deepEqual(triple.scene.planets.map((planet: { state: string }) => planet.state), ['crossing', 'crossing']);
  assert.deepEqual(JSON.parse(bridge(tripleRequest)), triple);
  const thinGap = JSON.parse(bridge(JSON.stringify({ time: 1, orbits: [
    { axis: 800000.000024, period: 12, epoch: 0, impact: 0, radius: 400000 },
    { axis: 800000.000024, period: 12, epoch: 2, impact: 0, radius: 400000 }
  ] })));
  const h = Math.abs(thinGap.scene.planets[0].x) - 400000;
  const lower = 100 * 2 * (h * Math.sqrt(1 - h * h) + Math.asin(h)) / Math.PI;
  assert.ok(h > 0 && thinGap.scene.light >= lower - 0.001);
  for (const separation of [1e-17, -1e-17, 1e-16]) {
    for (const horizontal of [false, true]) {
      const first = { axis: 3, period: 12, epoch: 0, impact: 0, radius: 0.2 };
      const second = { ...first, epoch: horizontal ? -separation * 2 / Math.PI : 0, impact: horizontal ? 0 : separation };
      const near = JSON.parse(bridge(JSON.stringify({ time: 0, orbits: [first, second] })));
      assert.ok(Math.abs(near.scene.light - 96) <= 0.001, `${separation} horizontal=${horizontal}: ${near.scene.light}`);
    }
  }
});
