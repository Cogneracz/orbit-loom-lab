import { test } from 'node:test';
import assert from 'node:assert/strict';
import { resolveState, canonicalSearch } from '../src/state.ts';

// Covers REQ-004, REQ-006, REQ-007, AC-005, AC-007, AC-008, AC-009.
test('presets resolve their comparison instants and defaults', () => {
  const ember = resolveState(new URLSearchParams('preset=ember-reach'));
  const veil = resolveState(new URLSearchParams('preset=veil-harbor'));
  assert.deepEqual([ember.preset.name, ember.time, ember.preset.crossingTime, ember.preset.clearTime, ember.preset.min, ember.preset.max], ['Ember Reach', 0, 0, 3, -6, 6]);
  assert.deepEqual([veil.preset.name, veil.time, veil.preset.crossingTime, veil.preset.clearTime, veil.preset.min, veil.preset.max], ['Veil Harbor', 6, 6, 10, 0, 24]);
});

// Covers REQ-007, AC-009.
test('malformed time recovers to the selected preset default', () => {
  for (const time of ['', '1x', 'NaN', 'Infinity', '1e999', '1e+0']) {
    assert.equal(resolveState(new URLSearchParams(`preset=veil-harbor&time=${time}`)).time, 6);
  }
  assert.equal(resolveState(new URLSearchParams('preset=unknown&time=2')).preset.id, 'ember-reach');
});

// Covers REQ-007, AC-008, AC-009.
test('finite values clamp inclusively and fractional canonical URLs round trip', () => {
  for (const [raw, expected] of [['-1', 0], ['0', 0], ['24', 24], ['25', 24]]) {
    assert.equal(resolveState(new URLSearchParams(`preset=veil-harbor&time=${raw}`)).time, expected);
  }
  const url = new URL('https://example.test/exhibit/orbit/?foo=a&foo=b&preset=ember-reach&time=0.125#scene');
  const canonical = canonicalSearch(url, resolveState(url.searchParams));
  assert.equal(canonical.pathname, '/exhibit/orbit/');
  assert.equal(canonical.hash, '#scene');
  assert.deepEqual(canonical.searchParams.getAll('foo'), ['a', 'b']);
  assert.equal(resolveState(canonical.searchParams).time, 0.125);
  assert.equal(resolveState(new URLSearchParams('time=-0')).time, 0);
  assert.equal(resolveState(new URLSearchParams('time=1e%2B0')).time, 1);
});
