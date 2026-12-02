import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

const version = execFileSync('go', ['version'], { encoding: 'utf8' });
if (!version.includes('go1.26.4 ')) throw new Error('Go 1.26.4 is required');
if (process.version !== 'v24.18.0' || execFileSync('npm', ['--version'], { encoding: 'utf8' }).trim() !== '11.19.0') throw new Error('Node 24.18.0 and npm 11.19.0 are required');
const goroot = execFileSync('go', ['env', 'GOROOT'], { encoding: 'utf8' }).trim();
mkdirSync('public', { recursive: true });
execFileSync('go', ['build', '-trimpath', '-buildvcs=false', '-ldflags=-buildid=', '-o', 'public/transit.wasm', './cmd/transit'], {
  env: { ...process.env, GOOS: 'js', GOARCH: 'wasm', CGO_ENABLED: '0' }, stdio: 'inherit'
});
copyFileSync(join(goroot, 'lib/wasm/wasm_exec.js'), 'public/wasm_exec.js');
