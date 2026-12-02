import { spawnSync } from 'node:child_process';
import assert from 'node:assert/strict';
import test from 'node:test';

test('spot discovery Python suite', () => {
  const result = spawnSync('python3', ['-I', '-B', 'test/test_spot_discovery.py', '-v'],
    { encoding: 'utf8', timeout: 30000 });
  assert.equal(result.status, 0, result.stderr || result.error?.message);
});
