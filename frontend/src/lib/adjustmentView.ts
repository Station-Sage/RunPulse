// 계획 조정 카드의 순수 표시 로직 (ADR-035).
import type { AdjustmentState, PlanAdjustment } from '$lib/types';

export type AdjustmentActions = 'decide' | 'undo' | 'none';

const STATE_TEXT: Partial<Record<AdjustmentState, string>> = {
	declined: '조정을 거절했어요 · 원래 계획대로 진행해요',
	undone: '조정을 되돌렸어요 · 원래 계획대로 진행해요',
	expired: '제안 기간이 지났어요',
	stale: '계획이 바뀌어 이 조정은 더 이상 적용되지 않아요'
};

export function adjustmentActions(state: AdjustmentState | undefined): AdjustmentActions {
	if (state === 'proposed') return 'decide';
	if (state === 'accepted') return 'undo';
	return 'none';
}

export function adjustmentStateText(state: AdjustmentState | undefined): string | null {
	return (state && STATE_TEXT[state]) || null;
}

export function adjustmentHeadline(state: AdjustmentState | undefined): string | null {
	if (state === 'proposed') return '오늘 훈련 조정 제안';
	if (state === 'accepted') return '조정 적용됨';
	return null;
}

/** 다음 세션 카드용 한 줄 배지 — 수락/거절 UI 는 히어로 한 곳에만 둔다. 활성 상태(제안·적용)만 표시. */
export function adjustmentBadge(state: AdjustmentState | undefined): string | null {
	if (state === 'proposed') return '조정 제안 있음 · 위 오늘의 권고에서 결정해요';
	if (state === 'accepted') return '조정 적용됨 · 위 오늘의 권고 참고';
	return null;
}

export function adjustmentDelta(adj: PlanAdjustment, label: (t: string) => string): string {
	const b = adj.before.workout_type ?? '';
	const a = adj.after.workout_type ?? '';
	const km = (v: number | null) => (v == null ? '-' : `${v}km`);
	const type = b === a ? label(a) : `${label(b)} → ${label(a)}`;
	return adj.before.distance_km === adj.after.distance_km
		? type
		: `${type} (${km(adj.before.distance_km)} → ${km(adj.after.distance_km)})`;
}

const CHIP: Record<string, (v: unknown) => string> = {
	pain: () => '통증 기록',
	illness: () => '질병 확인',
	injury: () => '부상 기록',
	checkin_pain: () => '체크인 통증',
	condition: () => '컨디션 신호',
	checkin_fatigue: (v) => `체크인 피로 ${v}/10`,
	crs: (v) => `CRS 레벨 ${v}`,
	acwr: (v) => `ACWR ${typeof v === 'number' ? v.toFixed(2) : v}`
};

/** 제안을 일으킨 신호(role=trigger)를 칩 텍스트로. v2 제안은 signals 가 없어 빈 배열. */
export function triggerChips(adj: PlanAdjustment): string[] {
	return (adj.signals ?? [])
		.filter((s) => s.role === 'trigger' && CHIP[s.signal])
		.map((s) => CHIP[s.signal](s.value));
}

/** 사유 표시 — 오늘 조정에 Today '오늘 이유' AI 문장이 있으면 그것을 요약 줄(key 'summary') 대신 쓴다(ADR-059 D20). */
export function adjustmentReasonView(adj: PlanAdjustment): { aiText: string | null; labels: string[] } {
	const w = adj.reason_wording;
	const aiText = w && w.source === 'ai' && w.text ? w.text : null;
	const labels = adj.reasons.filter((r) => r.label && !(aiText && r.key === 'summary')).map((r) => r.label);
	return { aiText, labels };
}
