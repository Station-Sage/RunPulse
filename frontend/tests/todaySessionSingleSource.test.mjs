import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { heroView } from '../src/lib/todayHero.ts';

const base = { state: 'pre', target_date: '2026-09-27', verdict: 'as_planned', today_result: null, adjustment: null, caveats: [],
	session: { id: 3, title: '템포', distance_m: 8000, pace_min: 300, pace_max: 320, zone: 3 } };

test('히어로는 세션 요약·상세 링크를 내지 않는다', () => {
	for (const state of ['pre', 'race_week']) {
		const v = heroView({ ...base, state });
		assert.equal(v.sub, '');
		assert.equal(v.cta, null);
	}
});

test('세션 요약은 다음 세션 카드가 sessionTargetParts 로 한 곳에서 그린다', () => {
	const card = readFileSync(new URL('../src/lib/components/NextSessionCard.svelte', import.meta.url), 'utf8');
	const hero = readFileSync(new URL('../src/lib/components/TodayHero.svelte', import.meta.url), 'utf8');
	assert.match(card, /sessionTargetParts/);
	assert.doesNotMatch(hero, /sessionDetail|세션 상세/);
});
