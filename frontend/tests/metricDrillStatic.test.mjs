import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), 'utf8');

describe('웰니스 카드 드릴 링크 (정적)', () => {
	for (const f of ['src/lib/components/WellnessTrends.svelte', 'src/lib/components/WellnessCores.svelte', 'src/routes/library/wellness/[date]/+page.svelte']) {
		it(`${f} 는 metricDetailHref 로 링크하고 주소를 직접 조립하지 않는다`, () => {
			const s = read(f);
			assert.match(s, /metricDetailHref/);
			assert.doesNotMatch(s, /library\/metrics\/(\{|\$\{)/);
		});
	}
	it('추세 카드에 UTRS MetricTerm 설명이 있다', () => {
		assert.match(read('src/lib/components/WellnessTrends.svelte'), /<MetricTerm slug="utrs"/);
	});
});
