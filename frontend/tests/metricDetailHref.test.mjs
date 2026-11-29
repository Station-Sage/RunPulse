import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { metricDetailHref } from '../src/lib/metricDetail.ts';

describe('metricDetailHref', () => {
	it('builds metric detail link with optional date', () => {
		assert.equal(metricDetailHref('', 'utrs'), '/library/metrics/utrs');
		assert.equal(metricDetailHref('/app', 'resting_hr', '2026-10-04'), '/app/library/metrics/resting_hr?date=2026-10-04');
		assert.equal(metricDetailHref('', 'utrs', null), '/library/metrics/utrs');
	});
});
