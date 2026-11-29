// 조정 수락/거절 UI 소유권 — 히어로 한 곳만, 다음 세션 카드는 배지.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../src/lib/components/${f}`, import.meta.url), 'utf8');

test('AdjustmentCard 는 TodayHero 에서만 렌더', () => {
	assert.match(read('TodayHero.svelte'), /<AdjustmentCard/);
	assert.doesNotMatch(read('NextSessionCard.svelte'), /AdjustmentCard/);
	assert.doesNotMatch(read('TodayNextSession.svelte'), /AdjustmentCard/);
});

test('NextSessionCard 는 adjustmentBadge 로 한 줄 배지만', () => {
	assert.match(read('NextSessionCard.svelte'), /adjustmentBadge/);
});
