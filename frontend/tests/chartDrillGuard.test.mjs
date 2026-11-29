// 회귀 가드(AUD-48959f): 체력·피로·폼 차트 범례가 메트릭 드릴로 이어져야 한다.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (p) => readFileSync(new URL(`../src/lib/components/${p}`, import.meta.url), 'utf8');

test('ChartSeriesLegend: 계열마다 openDrill(slug) 버튼', () => {
	const src = read('ChartSeriesLegend.svelte');
	assert.match(src, /openDrill\(s\.slug\)/);
	assert.match(src, /seriesSummary/);
});

test('FormChart 는 범례 컴포넌트를 렌더한다', () => {
	assert.match(read('FormChart.svelte'), /<ChartSeriesLegend\s*\/>/);
});
