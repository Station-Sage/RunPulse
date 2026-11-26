// 세션 목표 요약(거리·페이스·존) 한 곳 조립 — 다음 세션 카드가 유일한 표시처. 테스트: tests/sessionTarget.test.mjs
import type { ZoneBpm } from './types/index';
import { formatDistance, formatPaceRange } from './format.ts';

export interface SessionTargetInput {
	distance_m: number | null | undefined;
	pace_min: number | null | undefined;
	pace_max: number | null | undefined;
	zone: string | number | null | undefined;
	zone_bpm?: ZoneBpm | null;
}

/** ['8.0km', '5:00–5:20/km', 'Z3 140~150bpm'] — 값이 없는 항목은 뺀다. */
export function sessionTargetParts(s: SessionTargetInput): string[] {
	const parts: string[] = [];
	if (s.distance_m) parts.push(formatDistance(s.distance_m));
	const pace = formatPaceRange(s.pace_min ?? null, s.pace_max ?? null);
	if (pace) parts.push(pace);
	if (s.zone != null && s.zone !== '') {
		const z = `Z${String(s.zone).replace(/^Z/i, '')}`;
		const zb = s.zone_bpm;
		parts.push(zb ? `${z} ${zb.lo}${zb.hi ? `~${zb.hi}` : '+'}bpm` : z);
	}
	return parts;
}
