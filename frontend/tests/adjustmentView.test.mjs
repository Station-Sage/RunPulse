import test from 'node:test';
import assert from 'node:assert/strict';
import {
	adjustmentActions,
	adjustmentBadge,
	adjustmentDelta,
	adjustmentHeadline,
	adjustmentReasonView,
	adjustmentStateText
} from '../src/lib/adjustmentView.ts';

const side = (t, km) => ({ workout_type: t, distance_km: km, target_pace_min: null, target_pace_max: null, description: null });
const adj = (b, a) => ({ id: 1, goal_id: 1, workout_id: 1, date: 'd', op: 'x', before: b, after: a, reasons: [], decision: 'proposed', rev: 1, state: 'proposed' });
const label = (t) => ({ tempo: '템포', easy: '이지', rest: '휴식' })[t] ?? t;

test('adjustmentActions: 상태별 버튼', () => {
	assert.equal(adjustmentActions('proposed'), 'decide');
	assert.equal(adjustmentActions('accepted'), 'undo');
	for (const s of ['declined', 'undone', 'expired', 'stale', 'none', 'future', undefined]) assert.equal(adjustmentActions(s), 'none');
});

test('adjustmentStateText / headline', () => {
	assert.match(adjustmentStateText('stale'), /적용되지 않아요/);
	assert.equal(adjustmentStateText('proposed'), null);
	assert.equal(adjustmentHeadline('accepted'), '조정 적용됨');
	assert.equal(adjustmentHeadline('declined'), null);
});

test('adjustmentDelta: 유형·거리 변화', () => {
	assert.equal(adjustmentDelta(adj(side('tempo', 10), side('easy', 10)), label), '템포 → 이지');
	assert.equal(adjustmentDelta(adj(side('tempo', 10), side('rest', null)), label), '템포 → 휴식 (10km → -)');
	assert.equal(adjustmentDelta(adj(side('easy', 8), side('easy', 6)), label), '이지 (8km → 6km)');
});

test('triggerChips: trigger 역할 신호만 칩으로, v2(신호 없음)는 빈 배열', async () => {
	const { triggerChips } = await import('../src/lib/adjustmentView.ts');
	assert.deepEqual(triggerChips({ signals: undefined }), []);
	assert.deepEqual(
		triggerChips({
			signals: [
				{ signal: 'acwr', role: 'trigger', value: 1.6 },
				{ signal: 'crs', role: 'support', value: 1 },
				{ signal: 'checkin_fatigue', role: 'trigger', value: 8 },
				{ signal: 'unknown', role: 'trigger', value: 1 }
			]
		}),
		['ACWR 1.60', '체크인 피로 8/10']
	);
	// 부상 단독 트리거(ADR-058) — 정도·단계는 칩에 드러내지 않는다
	assert.deepEqual(triggerChips({ signals: [{ signal: 'injury', role: 'trigger', value: 2 }] }), ['부상 기록']);
});

test('adjustmentReasonView: AI 사유 문장이 있으면 요약 줄 대신, 없으면 규칙 줄 그대로', () => {
	const reasons = [{ key: 'summary', label: 'TSB 낮음' }, { key: 'readiness', label: '수면 짧음' }];
	const base = { ...adj(side('tempo', 10), side('easy', 6)), reasons };
	assert.deepEqual(adjustmentReasonView(base), { aiText: null, labels: ['TSB 낮음', '수면 짧음'] });
	const ai = { ...base, reason_wording: { text: '피로가 쌓여 오늘은 이지로 바꿔요.', source: 'ai' } };
	assert.deepEqual(adjustmentReasonView(ai), { aiText: '피로가 쌓여 오늘은 이지로 바꿔요.', labels: ['수면 짧음'] });
	const rule = { ...base, reason_wording: { text: 'x', source: 'rule' } };
	assert.equal(adjustmentReasonView(rule).aiText, null);
});

test('adjustmentBadge: 제안·적용만 한 줄 배지', () => {
	assert.match(adjustmentBadge('proposed'), /조정 제안/);
	assert.match(adjustmentBadge('accepted'), /조정 적용됨/);
	for (const s of ['declined', 'undone', 'expired', 'stale', undefined]) assert.equal(adjustmentBadge(s), null);
});
