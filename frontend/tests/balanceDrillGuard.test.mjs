// 균형 표 근거 드릴 — 축 source 중 메트릭 상세가 있는 슬러그만 링크로, 표에 링크가 렌더되도록 가드.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { drillLinks, tableRows } from '../src/lib/balanceView.ts';

test('drillLinks — 메트릭 슬러그만, computed_on 날짜로', () => {
	const l = drillLinks({ source: ['marathon_shape', 'planned_workouts'], computed_on: '2026-11-05' }, '2026-11-06');
	assert.deepEqual(l.map((x) => x.href), ['/library/metrics/marathon_shape?date=2026-11-05']);
});

test('drillLinks — computed_on 없으면 as_of, 비메트릭·빈 source 는 빈 배열', () => {
	assert.equal(drillLinks({ source: ['tids'], computed_on: null }, '2026-11-06')[0].href, '/library/metrics/tids?date=2026-11-06');
	assert.deepEqual(drillLinks({ source: [], computed_on: null }, '2026-11-06'), []);
	assert.deepEqual(drillLinks({ source: ['daily_wellness'], computed_on: null }, '2026-11-06'), []);
});

test('tableRows 가 drill 을 싣고 BalanceTable 이 렌더한다', () => {
	const axis = { key: 'quality', label: '품질', unit: '%', actual: 1, target: 2, basis: 'plan', score: 50, band: [80, 120], status: 'low', reason: null, reason_text: null, source: ['tids'], computed_on: null, stale: false };
	const rows = tableRows({ as_of: '2026-11-06', window_weeks: 8, state: 'ready', axes: [axis], compare: null, aux: {}, notes: [], stale_text: '' });
	assert.equal(rows[0].drill.length, 1);
	assert.match(readFileSync(new URL('../src/lib/components/BalanceTable.svelte', import.meta.url), 'utf8'), /r\.drill/);
});
