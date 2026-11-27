import { describe, expect, it } from 'vitest';
import { PLAN_HOME, planDetail, sessionDetail } from './ctaRoutes';

describe('ctaRoutes', () => {
	it('planDetail 은 플랜 goal id 로 상세 경로를 만든다', () => {
		expect(planDetail(7)).toBe('/coach/plan/7');
	});

	it('sessionDetail 은 플랜 goal id 와 날짜로 세션 경로를 만든다', () => {
		expect(sessionDetail(7, '2026-11-27')).toBe('/coach/plan/7/session/2026-11-27');
	});

	it('sessionDetail 은 id 나 날짜가 없으면 플랜 홈으로 떨어진다', () => {
		expect(sessionDetail(null, '2026-11-27')).toBe(PLAN_HOME);
		expect(sessionDetail(undefined, '2026-11-27')).toBe(PLAN_HOME);
		expect(sessionDetail(7, null)).toBe(PLAN_HOME);
		expect(sessionDetail(7, '')).toBe(PLAN_HOME);
	});
});
