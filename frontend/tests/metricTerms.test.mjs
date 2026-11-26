// lib/metricTerms.ts — 용어 사전·주별 요약 드릴 링크. (AUD-3cc651)
import test from 'node:test';
import assert from 'node:assert/strict';
import { METRIC_TERMS, termInfo, weekLinks } from '../src/lib/metricTerms.ts';

test('termInfo: 알려진 slug 는 라벨·설명, 모르는 slug 는 null', () => {
	assert.equal(termInfo('tsb').label, 'TSB');
	assert.ok(termInfo('ctl').what.length > 0);
	assert.equal(termInfo('nope'), null);
});

test('METRIC_TERMS: 모든 항목에 label·what 이 있다', () => {
	for (const [slug, t] of Object.entries(METRIC_TERMS)) {
		assert.ok(t.label && t.what, slug);
	}
});

test('weekLinks: 활동 목록은 주 범위, 메트릭은 주 마지막 날 기준', () => {
	const l = weekLinks('', { week_start: '2026-11-02', week_end: '2026-11-08' });
	assert.equal(l.activities, '/library/activities?from=2026-11-02&to=2026-11-08');
	assert.equal(l.ctl, '/library/metrics/ctl?date=2026-11-08');
	assert.equal(l.tsb, '/library/metrics/tsb?date=2026-11-08');
	assert.equal(l.sleep, '/library/metrics/sleep_score?date=2026-11-08');
});

test('weekLinks: base 경로 접두', () => {
	assert.ok(weekLinks('/app', { week_start: 'a', week_end: 'b' }).ctl.startsWith('/app/library/'));
});
