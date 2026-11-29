import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ctlEvidence } from '../src/lib/planDetailView.ts';

test('ctlEvidence: 값 없으면 null', () => {
	assert.equal(ctlEvidence('', null, null, '2026-11-27'), null);
});

test('ctlEvidence: 라이브러리 CTL 링크, 기준일 없으면 asOfText null', () => {
	const ev = ctlEvidence('/app', 41.4, null, '2026-11-27');
	assert.deepEqual(ev, { text: '41', href: '/app/library/metrics/ctl', asOfText: null });
});

test('ctlEvidence: 기준일이 있으면 date 쿼리와 문구', () => {
	const ev = ctlEvidence('', 41, '2026-11-26', '2026-11-27');
	assert.equal(ev.href, '/library/metrics/ctl?date=2026-11-26');
	assert.equal(ev.asOfText, '11월 26일 기준');
});
