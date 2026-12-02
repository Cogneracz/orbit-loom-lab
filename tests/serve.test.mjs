import { test, after } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, writeFileSync, unlinkSync } from 'node:fs';
import fs from 'node:fs';
import { syncBuiltinESMExports } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { PassThrough } from 'node:stream';
import { once } from 'node:events';

const root = mkdtempSync(join(tmpdir(), 'orbit-serve-'));
process.env.ORBIT_SITE_DIR = root;
const { handleRequest } = await import('../scripts/serve.mjs');
delete process.env.ORBIT_SITE_DIR;
after(() => rmSync(root, { recursive: true, force: true }));

function response() {
  const output = new PassThrough();
  output.statusCode = 0;
  output.headersSent = false;
  output.writeHead = function (status) {
    this.statusCode = status;
    this.headersSent = true;
    return this;
  };
  return output;
}

test('malformed request target returns 400', async () => {
  const output = response();
  const finished = once(output, 'finish');
  handleRequest({ method: 'GET', url: '//[' }, output);
  await finished;
  assert.equal(output.statusCode, 400);
});

test('asynchronous file-open failure returns 404', async () => {
  const path = join(root, 'missing.js');
  writeFileSync(path, 'content');
  const output = response();
  const finished = once(output, 'finish');
  handleRequest({ method: 'GET', url: '/exhibit/orbit/missing.js' }, output);
  unlinkSync(path);
  await finished;
  assert.equal(output.statusCode, 404);
});

test('asynchronous read failure closes a started response', async () => {
  const path = join(root, 'read.js');
  writeFileSync(path, 'content');
  const original = fs.createReadStream;
  const stream = new PassThrough();
  fs.createReadStream = () => stream;
  syncBuiltinESMExports();
  try {
    const output = response();
    const closed = once(output, 'close');
    handleRequest({ method: 'GET', url: '/exhibit/orbit/read.js' }, output);
    stream.emit('open', 1);
    stream.destroy(new Error('read failed'));
    await closed;
    assert.equal(output.statusCode, 200);
    assert.equal(output.destroyed, true);
  } finally {
    fs.createReadStream = original;
    syncBuiltinESMExports();
  }
});

test('client disconnect closes the file stream', async () => {
  const path = join(root, 'large.wasm');
  writeFileSync(path, Buffer.alloc(256 * 1024));
  const original = fs.createReadStream;
  let source;
  fs.createReadStream = (...args) => {
    source = original(...args);
    return source;
  };
  syncBuiltinESMExports();
  try {
    const output = response();
    handleRequest({ method: 'GET', url: '/exhibit/orbit/large.wasm' }, output);
    await once(output, 'data');
    const closed = once(source, 'close');
    output.destroy();
    await closed;
    assert.equal(source.closed, true);
  } finally {
    fs.createReadStream = original;
    syncBuiltinESMExports();
  }
});

test('disconnect before file open does not start a response', async () => {
  const path = join(root, 'early.wasm');
  writeFileSync(path, 'content');
  const original = fs.createReadStream;
  const source = new PassThrough();
  fs.createReadStream = () => source;
  syncBuiltinESMExports();
  try {
    const output = response();
    handleRequest({ method: 'GET', url: '/exhibit/orbit/early.wasm' }, output);
    const closed = new Promise((resolve) => source.once('close', resolve));
    output.destroy();
    source.emit('error', new Error('late read failure'));
    source.emit('open', 1);
    await closed;
    assert.equal(output.headersSent, false);
    assert.equal(source.destroyed, true);
  } finally {
    fs.createReadStream = original;
    syncBuiltinESMExports();
  }
});
