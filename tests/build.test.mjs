import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, mkdirSync, readFileSync, rmSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const build = resolve('scripts/build.mjs');
const packageScript = resolve('scripts/package.py');

test('Go kernel and bridge build together without writing over a source directory', () => {
  const result = spawnSync('go', ['build', './wasm', './cmd/transit'], { cwd: resolve('.'), encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr);
});

function fixture() {
  const root = mkdtempSync(join(tmpdir(), 'orbit-build-'));
  const bin = join(root, 'bin');
  mkdirSync(bin);
  writeFileSync(join(bin, 'git'), '#!/bin/sh\nif [ "$1" = rev-parse ]; then printf "%040d\\n" 0; elif [ -e dirty ]; then printf " M wasm/transit.go\\n"; fi\n', { mode: 0o700 });
  const env = { ...process.env, PATH: `${bin}:${process.env.PATH}` };
  return { root, bin, env };
}

test('dirty build cannot be packaged after source restoration', () => {
  const { root, env } = fixture();
  try {
    mkdirSync(join(root, 'public'));
    writeFileSync(join(root, 'public', 'source.json'), '{"sourceRevision":"stale"}');
    writeFileSync(join(root, 'dirty'), 'modified source');
    const result = spawnSync(process.execPath, [build], { cwd: root, env, encoding: 'utf8' });
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /Source changed during build/);
    unlinkSync(join(root, 'dirty'));
    const packageResult = spawnSync('python3.14', [packageScript], { cwd: root, env, encoding: 'utf8' });
    assert.notEqual(packageResult.status, 0);
    assert.equal(existsSync(join(root, 'dist', 'source.json')), false);
    assert.equal(existsSync(join(root, 'public', 'source.json')), false);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test('source change during compilation removes build output', () => {
  const { root, bin, env } = fixture();
  try {
    writeFileSync(join(bin, 'npm'), '#!/bin/sh\ntouch dirty\n', { mode: 0o700 });
    mkdirSync(join(root, 'node_modules', '.bin'), { recursive: true });
    writeFileSync(join(root, 'node_modules', '.bin', 'vite'), '#!/bin/sh\nexit 0\n', { mode: 0o700 });
    const result = spawnSync(process.execPath, [build], { cwd: root, env, encoding: 'utf8' });
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /Source changed during build/);
    assert.equal(existsSync(join(root, 'dist')), false);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test('clean completed build publishes its source revision', () => {
  const { root, bin, env } = fixture();
  try {
    mkdirSync(join(root, 'public'));
    writeFileSync(join(root, 'public', 'stale.txt'), 'untracked input');
    writeFileSync(join(bin, 'npm'), '#!/bin/sh\nmkdir public\nprintf "module" > public/transit.wasm\nprintf "runtime" > public/wasm_exec.js\n', { mode: 0o700 });
    writeFileSync(join(bin, 'python3.14'), '#!/bin/sh\nprintf "3.14.6 1.2.12\\n"\n', { mode: 0o700 });
    mkdirSync(join(root, 'node_modules', '.bin'), { recursive: true });
    writeFileSync(join(root, 'node_modules', '.bin', 'vite'), '#!/bin/sh\nmkdir dist\ncp -R public/. dist/\nprintf "built" > dist/index.html\n', { mode: 0o700 });
    writeFileSync(join(root, 'package-lock.json'), '{}');
    const result = spawnSync(process.execPath, [build], { cwd: root, env, encoding: 'utf8' });
    assert.equal(result.status, 0, result.stderr);
    const source = JSON.parse(readFileSync(join(root, 'dist', 'source.json'), 'utf8'));
    assert.equal(source.sourceRevision, '0'.repeat(40));
    assert.equal(source.validated, true);
    assert.equal(readFileSync(join(root, 'dist', 'index.html'), 'utf8'), 'built');
    assert.equal(readFileSync(join(root, 'dist', 'transit.wasm'), 'utf8'), 'module');
    assert.equal(readFileSync(join(root, 'dist', 'wasm_exec.js'), 'utf8'), 'runtime');
    assert.equal(existsSync(join(root, 'dist', 'stale.txt')), false);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test('working-tree preview builds a dirty checkout without authorizing packaging', () => {
  const { root, bin, env } = fixture();
  try {
    writeFileSync(join(root, 'dirty'), 'modified source');
    writeFileSync(join(bin, 'npm'), '#!/bin/sh\nmkdir public\nprintf "module" > public/transit.wasm\n', { mode: 0o700 });
    writeFileSync(join(bin, 'python3.14'), '#!/bin/sh\nprintf "3.14.6 1.2.12\\n"\n', { mode: 0o700 });
    mkdirSync(join(root, 'node_modules', '.bin'), { recursive: true });
    writeFileSync(join(root, 'node_modules', '.bin', 'vite'), '#!/bin/sh\nmkdir dist\ncp -R public/. dist/\n', { mode: 0o700 });
    writeFileSync(join(root, 'package-lock.json'), '{}');
    const result = spawnSync(process.execPath, [build, '--preview'], { cwd: root, env, encoding: 'utf8' });
    assert.equal(result.status, 0, result.stderr);
    const source = JSON.parse(readFileSync(join(root, 'dist', 'source.json'), 'utf8'));
    assert.equal(source.validated, false);
    assert.equal(source.sourceRevision, null);
    assert.equal(readFileSync(join(root, 'dist', 'transit.wasm'), 'utf8'), 'module');
    unlinkSync(join(root, 'dirty'));
    const python = spawnSync('python3.14', ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).stdout.trim();
    const packageResult = spawnSync(python, [packageScript], { cwd: root, env, encoding: 'utf8' });
    assert.notEqual(packageResult.status, 0);
    assert.match(packageResult.stderr, /not validated/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
