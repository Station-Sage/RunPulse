import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { metricHref, bandNote } from '../src/lib/wellnessLinks.ts';

describe('wellnessLinks', () => {
	it('metricHref builds library metric link with optional date', () => {
		assert.equal(metricHref('', 'utrs'), '/library/metrics/utrs');
		assert.equal(metricHref('/app', 'resting_hr', '2026-10-04'), '/app/library/metrics/resting_hr?date=2026-10-04');
	});
	it('bandNote shows span and sample count', () => {
		const dates = ['2026-10-01', '2026-10-10', '2026-10-30'];
		assert.equal(bandNote({ p25: 50, p75: 60 }, [55, null, 58], dates), '평소 50–60 · 최근 30일 · 표본 2일');
	});
	it('bandNote handles single date', () => {
		assert.equal(bandNote({ p25: 1, p75: 2 }, [1], ['2026-10-01']), '평소 1–2 · 최근 1일 · 표본 1일');
	});
});
