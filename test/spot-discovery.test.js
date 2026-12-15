import { spawnSync } from 'node:child_process';
import assert from 'node:assert/strict';
import test from 'node:test';

for (const suite of ['test_spot_discovery.py', 'test_discovery_events.py', 'test_spot_observations.py', 'test_publish_spot_discovery.py', 'test_altcoin_forward_warning.py', 'test_altcoin_sampled_forward.py']) {
  test(`spot discovery Python suite: ${suite}`, () => {
    const result = spawnSync('python3', ['-I', '-B', `test/${suite}`, '-v'],
      { encoding: 'utf8', timeout: 120000 });
    assert.equal(result.status, 0, result.stderr || result.error?.message);
  });
}

test('offline first-sample outcome and provenance suites', () => {
  const result = spawnSync('python3', ['-I', '-B', '-m', 'unittest', 'discover',
    '-s', 'scripts/research', '-p', 'test_first_sample*.py'], { encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr || result.error?.message);
});
