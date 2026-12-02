import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createHash } from 'node:crypto';

const directory = mkdtempSync(join(tmpdir(), 'orbit-reproduce-'));
try {
  const hashes = [];
  for (let index = 0; index < 2; index++) {
    rmSync('dist', { recursive: true, force: true });
    rmSync('public', { recursive: true, force: true });
    execFileSync('npm', ['run', 'build'], { stdio: 'inherit' });
    const output = join(directory, `build-${index}.tar.gz`);
    execFileSync('python3.14', ['scripts/package.py', '--output', output], { stdio: 'inherit' });
    hashes.push(createHash('sha256').update(readFileSync(output)).digest('hex'));
  }
  if (hashes[0] !== hashes[1]) throw new Error('Clean builds produced different archive digests');
  process.stdout.write(`sha256:${hashes[0]}\n`);
} finally {
  rmSync(directory, { recursive: true, force: true });
}
