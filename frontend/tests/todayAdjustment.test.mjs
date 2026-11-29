import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dayAdjustmentOf, heroAdjustmentOf } from '../src/lib/todayAdjustment.ts';

const side = (t) => ({ workout_type: t, distance_km: null, target_pace_min: null, target_pace_max: null, description: null });
const day = (over = {}) => ({
	id: 1, original_type: 'tempo', adjusted_type: 'easy', adjusted: false, adjustment_reason: '요약 사유', state: 'proposed',
	adjustment: { id: 9, before: side('tempo'), after: side('easy'), reasons: [{ key: 'tsb', label: 'TSB 낮음' }], state: 'proposed' },
	...over
});

test('dayAdjustmentOf: 조정이 있는 응답만 통과', () => {
	assert.equal(dayAdjustmentOf(null), null);
	assert.equal(dayAdjustmentOf({ adjusted: false, adjustment_reason: null }), null);
	assert.equal(dayAdjustmentOf(day({ adjustment: null })), null);
	assert.ok(dayAdjustmentOf(day()));
});

test('heroAdjustmentOf: 카드와 같은 조정에서 사유·전/후 이름', () => {
	const h = heroAdjustmentOf(day());
	assert.equal(h.reason, 'TSB 낮음');
	assert.equal(h.from, '템포');
	assert.equal(h.to, '쉬운 달리기'); // 카드(AdjustmentCard)와 같은 workoutLabel
	assert.equal(heroAdjustmentOf(null), null);
});

test('heroAdjustmentOf: 조정 사이드 유형이 없으면 응답의 유형, 사유 없으면 요약 사유', () => {
	const h = heroAdjustmentOf(day({ adjustment: { id: 9, before: side(null), after: side(null), reasons: [], state: 'proposed' } }));
	assert.equal(h.reason, '요약 사유');
	assert.equal(h.from, '템포');
});

test('히어로는 briefing 조정 필드를 읽지 않고 같은 카드로 가는 앵커를 둔다', () => {
	const read = (f) => readFileSync(new URL(`../src/lib/${f}`, import.meta.url), 'utf8');
	assert.doesNotMatch(read('todayHero.ts'), /b\.adjustment\.(reason|from|to)/);
	assert.match(read('components/TodayHero.svelte'), /href="#hero-adjustment-card"/);
	assert.match(read('components/TodayHero.svelte'), /id="hero-adjustment-card"/);
});
