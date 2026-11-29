// 가드 — 전문 용어 라벨이 나오는 화면에 MetricTerm 이 붙어 있어야 한다. (AUD-3cc651)
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { METRIC_TERMS } from '../src/lib/metricTerms.ts';

const src = (p) => readFileSync(new URL(`../src/${p}`, import.meta.url), 'utf8');

const SURFACES = {
	'lib/components/WeekDigestList.svelte': ['ctl', 'tsb'],
	'lib/components/MonthLoadSparkline.svelte': ['ctl', 'atl'],
	'lib/components/TodayNarrative.svelte': ['ctl'],
	'routes/today/month/[ym]/+page.svelte': ['ctl'],
	'routes/today/+page.svelte': [],
	'routes/library/wellness/[date]/+page.svelte': [],
	'lib/components/BalanceTable.svelte': []
};

for (const [file, slugs] of Object.entries(SURFACES)) {
	test(`${file}: MetricTerm 사용`, () => {
		const s = src(file);
		assert.match(s, /<MetricTerm\b/);
		for (const slug of slugs) assert.ok(s.includes(`slug="${slug}"`), `${slug} 누락`);
	});
}

test('사용된 고정 slug 는 모두 용어 사전에 있다', () => {
	for (const slugs of Object.values(SURFACES)) for (const s of slugs) assert.ok(METRIC_TERMS[s], s);
});

test('WeekDigestList: CTL·최저 TSB 수치는 링크 안에 있다', () => {
	const s = src('lib/components/WeekDigestList.svelte');
	assert.match(s, /<a href=\{L\.ctl\}[^>]*>CTL /);
	assert.match(s, /<a href=\{L\.tsb\}[^>]*>최저 TSB /);
});
