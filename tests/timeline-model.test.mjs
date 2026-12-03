import assert from 'node:assert/strict';
import test from 'node:test';
import { RUN_SECONDS, timelineEvents, timelineSample } from '../src/timeline-model.js';

test('the clock maps the motor stages and hold to deterministic thin-lens states', () => {
  const start = timelineSample(0), focus = timelineSample(4), stopped = timelineSample(12);
  assert.equal(start.config.screenDistanceMm, 420);
  assert.ok(Math.abs(start.solution.screen.blurRadiusMm - 3.6) < 1e-12);
  assert.equal(focus.config.screenDistanceMm, 300);
  assert.equal(focus.solution.screen.blurRadiusMm, 0);
  assert.equal(timelineSample(6).config.apertureDiameterMm, 12);
  assert.equal(timelineSample(8).solution.light.collectedRelative, 1 / 9);
  assert.equal(stopped.config.objectDistanceMm, 120);
  assert.equal(stopped.solution.image.kind, 'virtual');
  assert.deepEqual(timelineSample(RUN_SECONDS).solution, stopped.solution);
  assert.deepEqual(timelineSample(-1), start);
  assert.deepEqual(timelineSample(20), timelineSample(RUN_SECONDS));
  assert.throws(() => timelineSample(NaN), TypeError);
});

test('the graph events land on the calculated blur threshold and exact parallel boundary', () => {
  const [, enter, , , exit, parallel] = timelineEvents;
  for (const { time } of [enter, exit]) {
    assert.ok(Math.abs(timelineSample(time).solution.screen.blurRadiusMm - .1) < 1e-12);
  }
  assert.equal(timelineSample(parallel.time - .01).solution.image.kind, 'real');
  assert.equal(timelineSample(parallel.time).solution.image.distanceMm, null);
  assert.equal(timelineSample(parallel.time).solution.image.kind, 'infinity');
  assert.equal(timelineSample(parallel.time + .01).solution.image.kind, 'virtual');
});
