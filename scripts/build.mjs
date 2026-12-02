import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync, rmSync, writeFileSync } from 'node:fs';

rmSync('dist', { recursive: true, force: true });
rmSync('public', { recursive: true, force: true });
const revision = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
if (!/^[0-9a-f]{40}$/.test(revision) || (process.env.RIVET_SOURCE_REVISION && process.env.RIVET_SOURCE_REVISION !== revision)) throw new Error('Invalid source revision');
function requireCleanSource() {
  if (execFileSync('git', ['status', '--porcelain', '--untracked-files=normal'], { encoding: 'utf8' }).trim() ||
      execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim() !== revision) throw new Error('Source changed during build');
}
requireCleanSource();
try {
  execFileSync('npm', ['run', 'build:wasm'], { stdio: 'inherit' });
  execFileSync('node_modules/.bin/vite', ['build'], { stdio: 'inherit' });
  requireCleanSource();
  const python = execFileSync('python3.14', ['-c', 'import platform,zlib; print(platform.python_version(),zlib.ZLIB_RUNTIME_VERSION)'], { encoding: 'utf8' }).trim();
  if (python !== '3.14.6 1.2.12') throw new Error('Python 3.14.6 with zlib 1.2.12 is required');
  const lockDigest = createHash('sha256').update(readFileSync('package-lock.json')).digest('hex');
  requireCleanSource();
  writeFileSync('dist/source.json', JSON.stringify({ sourceRevision: revision, validated: true, toolchain: { node: process.version, npm: '11.19.0', go: '1.26.4', python, lockDigest } }) + '\n');
} catch (error) {
  rmSync('dist', { recursive: true, force: true });
  throw error;
}
