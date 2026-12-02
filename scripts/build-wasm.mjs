import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';

const version = execFileSync('go', ['version'], { encoding: 'utf8' });
if (!version.includes('go1.26.4 ')) throw new Error('Go 1.26.4 is required');
if (process.version !== 'v24.18.0' || execFileSync('npm', ['--version'], { encoding: 'utf8' }).trim() !== '11.19.0') throw new Error('Node 24.18.0 and npm 11.19.0 are required');
const goroot = execFileSync('go', ['env', 'GOROOT'], { encoding: 'utf8' }).trim();
mkdirSync('public', { recursive: true });
execFileSync('go', ['build', '-trimpath', '-buildvcs=false', '-ldflags=-buildid=', '-o', 'public/transit.wasm', './wasm'], {
  env: { ...process.env, GOOS: 'js', GOARCH: 'wasm', CGO_ENABLED: '0' }, stdio: 'inherit'
});
copyFileSync(join(goroot, 'lib/wasm/wasm_exec.js'), 'public/wasm_exec.js');
const revision = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
if (!/^[0-9a-f]{40}$/.test(revision) || (process.env.RIVET_SOURCE_REVISION && process.env.RIVET_SOURCE_REVISION !== revision)) throw new Error('Invalid source revision');
const python = execFileSync('python3.14', ['-c', 'import platform,zlib; print(platform.python_version(),zlib.ZLIB_RUNTIME_VERSION)'], { encoding: 'utf8' }).trim();
if (python !== '3.14.6 1.2.12') throw new Error('Python 3.14.6 with zlib 1.2.12 is required');
const lockDigest = createHash('sha256').update(readFileSync('package-lock.json')).digest('hex');
writeFileSync('public/source.json', JSON.stringify({ sourceRevision: revision, toolchain: { node: process.version, npm: '11.19.0', go: '1.26.4', python, lockDigest } }) + '\n');
