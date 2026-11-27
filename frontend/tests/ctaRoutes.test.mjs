import test from 'node:test';
import assert from 'node:assert/strict';
import { PLAN_HOME, planDetail, sessionDetail } from '../src/lib/ctaRoutes.ts';

test('planDetail 은 플랜 goal id 로 상세 경로를 만든다', () => {
	assert.equal(planDetail(7), '/coach/plan/7');
});

test('sessionDetail 은 플랜 goal id 와 날짜로 세션 경로를 만든다', () => {
	assert.equal(sessionDetail(7, '2026-11-27'), '/coach/plan/7/session/2026-11-27');
});

test('sessionDetail 은 id 나 날짜가 없으면 플랜 홈으로 떨어진다', () => {
	assert.equal(sessionDetail(null, '2026-11-27'), PLAN_HOME);
	assert.equal(sessionDetail(undefined, '2026-11-27'), PLAN_HOME);
	assert.equal(sessionDetail(7, null), PLAN_HOME);
	assert.equal(sessionDetail(7, ''), PLAN_HOME);
});
