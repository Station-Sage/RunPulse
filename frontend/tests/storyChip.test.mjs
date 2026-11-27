import test from 'node:test';
import assert from 'node:assert/strict';
import { chipHref } from '../src/lib/storyChip.ts';

test('CTL 칩은 지표 상세로', () => {
	assert.equal(chipHref('', { slug: 'ctl', activity_id: null }), '/library/metrics/ctl');
	assert.equal(chipHref('/app', { slug: 'ctl' }), '/app/library/metrics/ctl');
});

test('최장 칩은 활동 상세로', () => {
	assert.equal(chipHref('', { slug: null, activity_id: 42 }), '/library/42');
});

test('대상 없는 칩·이전 응답은 null', () => {
	assert.equal(chipHref('', { slug: null, activity_id: null }), null);
	assert.equal(chipHref('', {}), null);
});
