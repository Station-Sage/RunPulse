import { test } from 'node:test';
import assert from 'node:assert/strict';
import { emptyTrendData, shouldFetchChart } from '../src/lib/todayChart.ts';

test('shouldFetchChart — CTL 없으면 추세 요청 안 함 (T-25)', () => {
	assert.equal(shouldFetchChart({ status: { training_status: { ctl: null } } }), false);
	assert.equal(shouldFetchChart({ status: { training_status: { ctl: 42.1 } } }), true);
	assert.equal(shouldFetchChart({ status: { training_status: { ctl: 0 } } }), true);
});

test('emptyTrendData', () => {
	assert.deepEqual(emptyTrendData('tsb').points, []);
});

import { readFileSync } from 'node:fs';
test('TodayFormChart·FormChart — onEvidence 전달 및 스크럽 라벨 드릴 버튼', () => {
	const rd = (f) => readFileSync(new URL(f, import.meta.url), 'utf8');
	assert.match(rd('../src/lib/components/TodayFormChart.svelte'), /\{onEvidence\}/);
	const chart = rd('../src/lib/components/FormChart.svelte');
	assert.match(chart, /scopeType: 'daily'/);
	assert.match(chart, /data-testid="readout-\{it\.slug\}"/);
	assert.match(rd('../src/routes/today/+page.svelte'), /<TodayFormChart[^>]*onEvidence=\{openEvidence\}/);
});
