import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { narrativeHeadline } from '../src/lib/todayHero.ts';

test('state 가 있으면 headline 문단을 노출하지 않는다 (판정은 h1 하나)', () => {
	for (const state of ['pre', 'done', 'extra', 'rest', 'race_week', 'race_day']) {
		assert.equal(narrativeHeadline({ state, headline: '회복을 우선하세요' }), null);
	}
});

test('state 가 없을 때만 headline 이 대신 노출된다', () => {
	assert.equal(narrativeHeadline({ headline: '회복을 우선하세요' }), '회복을 우선하세요');
	assert.equal(narrativeHeadline({ state: null, headline: '' }), null);
});

test('TodayHero 는 narrativeHeadline 으로만 headline 문단을 그린다', () => {
	const src = readFileSync(new URL('../src/lib/components/TodayHero.svelte', import.meta.url), 'utf8');
	assert.match(src, /narrativeHeadline\(briefing\)/);
	assert.doesNotMatch(src, /if briefing\.headline/);
});
