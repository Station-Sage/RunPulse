import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), 'utf8');

describe('웰니스 30일 추세 카드 드릴 링크 (AUD-9c0b0e)', () => {
	const trends = read('src/lib/components/WellnessTrends.svelte');

	it('SERIES 6개 카드가 모두 메트릭 키를 가진다', () => {
		for (const key of ['utrs', 'sleep_score', 'hrv_last_night', 'resting_hr', 'body_battery_high', 'avg_stress']) {
			assert.match(trends, new RegExp(`\\['${key}'`));
		}
	});

	it('각 카드를 마지막 날짜 기준 메트릭 상세 링크로 감싼다', () => {
		assert.match(trends, /<a href=\{metricDetailHref\(base, key, t\.dates\[t\.dates\.length - 1\]\)\}/);
		assert.match(trends, /<\/a>/);
	});

	it('WellnessCores 도 같은 헬퍼로 링크한다', () => {
		assert.match(read('src/lib/components/WellnessCores.svelte'), /metricDetailHref/);
	});
});
