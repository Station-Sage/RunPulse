import { test } from 'node:test';
import assert from 'node:assert/strict';
import { FORM_CHART_SERIES, seriesSummary, seriesBySlug } from '../src/lib/chartSeries.ts';

test('범례 계열은 CTL·ATL·TSB 순서이고 slug 가 메트릭 이름과 같다', () => {
	assert.deepEqual(FORM_CHART_SERIES.map((s) => s.slug), ['ctl', 'atl', 'tsb']);
});

test('seriesSummary: 계산식과 출처를 함께 담는다', () => {
	const t = seriesSummary(seriesBySlug('tsb'));
	assert.match(t, /CTL/);
	assert.match(t, /RunPulse · formula_v1/);
});

test('seriesBySlug: 모르는 slug 는 null', () => {
	assert.equal(seriesBySlug('nope'), null);
});
