import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sessionTargetParts } from '../src/lib/sessionTarget.ts';

test('sessionTargetParts: 거리·페이스·존 순서', () => {
	assert.deepEqual(
		sessionTargetParts({ distance_m: 8000, pace_min: 300, pace_max: 320, zone: 3, zone_bpm: { lo: 140, hi: 150 } }),
		['8.0km', '5:00–5:20/km', 'Z3 140~150bpm']
	);
});

test('sessionTargetParts: 빈 값은 생략, Z 접두 중복 방지', () => {
	assert.deepEqual(sessionTargetParts({ distance_m: null, pace_min: null, pace_max: null, zone: 'Z2' }), ['Z2']);
	assert.deepEqual(sessionTargetParts({ distance_m: 0, pace_min: null, pace_max: null, zone: '' }), []);
});
