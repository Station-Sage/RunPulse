// Today 히어로·게이지 순수 로직 — 문구 조립, 조사, 게이지 기하. 테스트: tests/todayHero.test.mjs
// 세션 요약(거리·페이스·존)은 다음 세션 카드(sessionTarget.ts)가 유일한 표시처 — 히어로는 판정·근거만.
// 판정·등급은 서버(bands.py / readiness_decision)가 내려준 값만 쓴다. 여기서는 임계값을 두지 않는다.
import type { BriefingCaveat, BriefingStateFields } from './types/index';
import { holdText } from './freshness.ts';
import { isAiWorded } from './aiWording.ts';
import { formatDistance, formatForm, formatPace, formatDuration } from './format.ts';
import type { HeroAdjustment } from './todayAdjustment.ts';

const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토'];

function hasFinalConsonant(word: string): boolean {
	const code = word.charCodeAt(word.length - 1) - 0xac00;
	return code >= 0 && code <= 11171 && code % 28 !== 0;
}

/** 받침이 있으면 '을', 없으면 '를'. */
export function eulReul(word: string): string {
	return `${word}${hasFinalConsonant(word) ? '을' : '를'}`;
}

/** 받침 없음/ㄹ받침이면 '로', 그 외 받침이면 '으로'. */
export function euroRo(word: string): string {
	const code = word.charCodeAt(word.length - 1) - 0xac00;
	const final = code >= 0 && code <= 11171 ? code % 28 : 0;
	return `${word}${final === 0 || final === 8 ? '로' : '으로'}`;
}

/** '2026-09-29' → '9월 29일 (화)' */
export function shortDate(date: string): string {
	const [y, m, d] = date.split('-').map(Number);
	return `${m}월 ${d}일 (${WEEKDAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]})`;
}

/** "아침 기준 · 9월 27일 (일)" — 하루 한 번 아침 스냅샷임을 밝히는 B3 헤더 문구. */
export function morningAsOf(date: string): string {
	const [y, m, d] = date.split('-').map(Number);
	const dow = WEEKDAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()];
	return `아침 기준 · ${m}월 ${d}일 (${dow})`;
}

export interface HeroView {
	headline: string;
	sub: string;
	adjustment: string | null;
	hold: string | null;
	/** adjustment/hold 줄이 AI 다듬은 문장인지(AiMark 표시). */
	aiWorded: boolean;
	tone: 'neutral' | 'caution' | 'done';
	cta: 'plan_new' | 'plan' | 'activity' | 'race_hub' | null;
}

/** 휴식·레이스 당일 근거 재료 — 서버가 내려준 게이지 값·목표만(임계값 판정 없음). */
export interface HeroEvidence {
	tsb?: number | null;
	cirs?: number | null;
	goal?: { target_time_sec: number | null; target_pace_sec_km: number | null } | null;
}

export const EVIDENCE_PENDING = '근거 수집 중';

/** 'TSB −12 · CIRS 45' — 없는 값은 생략, 둘 다 없으면 '근거 수집 중'. */
export function restEvidenceText(ev: HeroEvidence | null | undefined): string {
	const parts: string[] = [];
	if (ev?.tsb != null) parts.push(`TSB ${formatForm(ev.tsb)}`);
	if (ev?.cirs != null) parts.push(`CIRS ${Math.round(ev.cirs)}`);
	return parts.length ? parts.join(' · ') : EVIDENCE_PENDING;
}

/** '목표 3:19:00 · 3:57/km' — 없는 값은 생략, 둘 다 없으면 '근거 수집 중'. */
export function raceEvidenceText(goal: HeroEvidence['goal']): string {
	const parts: string[] = [];
	if (goal?.target_time_sec != null) parts.push(`목표 ${formatDuration(goal.target_time_sec)}`);
	if (goal?.target_pace_sec_km != null) parts.push(formatPace(goal.target_pace_sec_km));
	return parts.length ? parts.join(' · ') : EVIDENCE_PENDING;
}

/** briefing.state → 히어로 문구. 완료 비율은 신뢰 가능할 때만(서버가 null이면 생략).
 *  조정 줄 재료(adj)는 todays-adjustment 한 출처에서만 받는다 — briefing 의 조정 필드는 쓰지 않는다. */
export function heroView(b: BriefingStateFields, adj: HeroAdjustment | null = null, ev: HeroEvidence | null = null): HeroView {
	const v = reasonView(b, adj);
	const base = heroBase(b, adj, v.adjustment, v.hold, ev);
	return { ...base, aiWorded: v.aiWorded && !!(base.adjustment || base.hold) };
}

/** 조정·보류 줄 — AI 문장(source==='ai')이 있으면 그 문장, 아니면 규칙 조립. */
function reasonView(b: BriefingStateFields, adj: HeroAdjustment | null): { adjustment: string | null; hold: string | null; aiWorded: boolean } {
	const ai = isAiWorded(b.reason_wording) ? (b.reason_wording?.text ?? null) : null;
	if (adj) {
		const rule = `⚠ ${adj.reason ? `${adj.reason} → ` : ''}${eulReul(adj.from)} ${euroRo(adj.to)}`;
		return { adjustment: ai ? `⚠ ${ai}` : rule, hold: null, aiWorded: !!ai };
	}
	const rule = holdText(b.hold_reason);
	return { adjustment: null, hold: rule && ai ? ai : rule, aiWorded: !!(rule && ai) };
}

function heroBase(b: BriefingStateFields, adj: HeroAdjustment | null, adjustment: string | null, hold: string | null, ev: HeroEvidence | null): Omit<HeroView, 'aiWorded'> {
	const km = b.today_result ? formatDistance(b.today_result.distance_m) : '';
	const doneKm = km ? ` ${km}` : '';
	switch (b.state) {
		case 'pre':
			return { headline: `오늘 · ${b.session?.title ?? '훈련'}`, sub: '', adjustment, hold,
				tone: adj ? 'caution' : 'neutral', cta: null };
		case 'done': {
			const ratio = b.today_result?.plan_ratio_pct;
			return { headline: `오늘 완료 ✓${doneKm}`, sub: ratio != null ? `계획의 ${ratio}%` : '', adjustment: null, hold: null,
				tone: 'done', cta: 'activity' };
		}
		case 'extra':
			return { headline: `오늘 ${km} 달렸어요`, sub: '', adjustment: null, hold: null, tone: 'done', cta: 'activity' };
		case 'rest':
			return { headline: '오늘은 휴식', sub: restEvidenceText(ev), adjustment, hold, tone: adj ? 'caution' : 'neutral', cta: ev?.goal ? 'race_hub' : null };
		case 'pre_plan': {
			const date = b.session?.date;
			return { headline: '플랜이 아직 시작 전이에요', sub: date ? `${shortDate(date)}부터 시작해요${b.session?.title ? ` · 첫 훈련 ${b.session.title}` : ''}` : '',
				adjustment: null, hold: null, tone: 'neutral', cta: 'plan' };
		}
		case 'skipped':
			return { headline: '오늘은 건너뛰었어요', sub: b.session?.title ? `원래 계획 · ${b.session.title}` : '',
				adjustment: null, hold: null, tone: 'neutral', cta: 'plan' };
		case 'completed':
			return { headline: '오늘 완료 ✓ (수동 기록)', sub: b.session?.title ? `계획 · ${b.session.title}` : '',
				adjustment: null, hold: null, tone: 'done', cta: 'plan' };
		case 'race_week':
			if (b.today_result) { // 이미 뛴 날은 done 계열 문구가 레이스 주간 문구보다 앞선다
				const ratio = b.today_result.plan_ratio_pct;
				return { headline: `오늘 완료 ✓${doneKm}`, sub: ratio != null ? `계획의 ${ratio}%` : '', adjustment: null, hold: null,
					tone: 'done', cta: 'activity' };
			}
			return { headline: b.session?.title ? `레이스 주간 · 오늘 ${b.session.title}` : '레이스 주간이에요', sub: '', adjustment, hold,
				tone: adj ? 'caution' : 'neutral', cta: null };
		case 'race_day':
			return { headline: '오늘은 레이스 날이에요', sub: raceEvidenceText(ev?.goal), adjustment: null, hold: null, tone: 'neutral', cta: 'race_hub' };
		default:
			return { headline: '아직 훈련 계획이 없어요', sub: '목표 레이스를 정하면 오늘 할 훈련을 알려드려요.',
				adjustment: null, hold: null, tone: 'neutral', cta: 'plan_new' };
	}
}

/** 플랜 상태 판정(state)이 있으면 h1 이 유일한 판정 — readiness 서술(headline)은 두 번째 판정이 되므로 노출하지 않는다.
 *  state 가 없을 때(판정 미생성)만 headline 이 대신 판정 문장 역할을 한다. */
export function narrativeHeadline(b: { state?: string | null; headline?: string | null }): string | null {
	return b.state ? null : b.headline || null;
}

/** 결손 caveat → 안내 문구(판정은 있는 데이터 기준임을 밝힘). */
export function caveatText(c: BriefingCaveat, providerName: (k: string) => string): string {
	if (c.code === 'source_missing') {
		const who = c.provider ? providerName(c.provider) : '일부 소스';
		return `${who} 데이터가 ${c.days ?? 1}일째 들어오지 않아 있는 데이터 기준으로 판단했어요.`;
	}
	return '일부 데이터가 없어 있는 데이터 기준으로 판단했어요.';
}

/** TSB 양방향 반원 바늘 각도(도). -40..+40 → 180..0 (음수 왼쪽). 범위 밖은 clamp. */
export function bipolarAngle(value: number, limit = 40): number {
	const v = Math.min(limit, Math.max(-limit, value));
	return 180 - ((v + limit) / (2 * limit)) * 180;
}

/** CIRS 3분할 트랙 마커 위치(0~100%). */
export function trackPct(value: number, min = 0, max = 100): number {
	if (!(max > min)) return 0;
	return Math.min(100, Math.max(0, ((value - min) / (max - min)) * 100));
}

/** 전일 대비 표시: +3 / -2 / 0 / null이면 ''. */
export function deltaText(delta: number | null | undefined): string {
	if (delta == null) return '';
	if (delta === 0) return '±0';
	return `${delta > 0 ? '+' : '−'}${Math.abs(delta)}`;
}
