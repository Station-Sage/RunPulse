// Today 히어로 조정 줄의 단일 출처 — getTodaysAdjustment(todays-adjustment) 응답만 쓴다. 테스트: tests/todayAdjustment.test.mjs
// briefing.adjustment 는 캐시 시점이 달라 카드(AdjustmentCard)와 어긋날 수 있어 문구 재료로 쓰지 않는다.
import type { TodaysAdjustment } from './types/index';
import { workoutLabel } from './format.ts';

/** 오늘 조정 응답(조정 없음 형태 포함). */
export type DayAdjustmentInput = TodaysAdjustment | { adjusted: false; adjustment_reason: null } | null | undefined;

/** 히어로 조정 줄 재료 — 사유와 전/후 운동 이름. */
export interface HeroAdjustment {
	reason: string | null;
	from: string;
	to: string;
}

/** 수락/거절 카드가 그려질 조정이 있는 응답만 통과. 없으면 null. */
export function dayAdjustmentOf(a: DayAdjustmentInput): TodaysAdjustment | null {
	return a && 'state' in a && a.adjustment ? a : null;
}

/** 히어로 줄 재료. 카드와 같은 조정(adjustment.before/after)에서 이름을 뽑고, 없으면 응답의 원본/조정 유형. */
export function heroAdjustmentOf(a: DayAdjustmentInput): HeroAdjustment | null {
	const day = dayAdjustmentOf(a);
	if (!day) return null;
	const adj = day.adjustment!;
	const from = adj.before.workout_type ?? day.original_type;
	const to = adj.after.workout_type ?? day.adjusted_type;
	if (!from || !to) return null;
	const reason = adj.reasons[0]?.label ?? day.adjustment_reason ?? null;
	return { reason, from: workoutLabel(from), to: workoutLabel(to) };
}
