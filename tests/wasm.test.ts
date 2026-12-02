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
  assert.ok(JSON.parse(bridge('{')).error);
  assert.ok(JSON.parse(bridge(JSON.stringify({ time: 0, orbits: [{}] }))).error);
  const clear = JSON.parse(bridge(JSON.stringify({ time: 3, orbits })));
  assert.equal(clear.scene.light, 100);
});
