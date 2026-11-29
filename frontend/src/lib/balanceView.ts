// Training Balance 표시 문구(순수) — 상태·기준·주석 텍스트, 요약 문장, 표 행. 테스트: tests/balanceView.test.mjs
import { formatPace } from './format.ts';
import { metricDetailHref } from './metricDetail.ts';
import type { BalanceAxis, BalanceBasis, BalanceStatus, TrainingBalance } from './types/trainingBalance.ts';

export const STATUS_TEXT: Record<BalanceStatus, string> = { low: '부족', balanced: '균형', high: '과다' };
export const STATUS_MARK: Record<BalanceStatus, string> = { low: '▼', balanced: '', high: '▲' };
export const STATUS_CLASS: Record<BalanceStatus, string> = {
	low: 'text-status-caution',
	balanced: 'text-status-good',
	high: 'text-status-caution'
};
export const BASIS_TEXT: Record<BalanceBasis, string> = {
	plan: '플랜',
	goal: '목표',
	default_rule: '기본 기준',
	personal_peak: '개인 최고',
	personal_baseline: '개인 60일 평소'
};
export const NOTE_TEXT: Record<string, string> = {
	zone_boundary_vdot: '이지·품질 구간 경계는 VDOT 기반 페이스라, VDOT 가 낮게 잡히면 품질이 많게 집계돼요.',
	quality_includes_races: '품질 강도에는 대회 기록도 포함돼요.',
	long_run_includes_races: '롱런은 최근 12주 최장 1회 값이라 하프 등 대회도 롱런으로 잡혀요.',
	volume_personal_peak: '플랜이 없어 볼륨 목표는 최근 26주 개인 최고 지속 볼륨이에요.',
	default_rule_assumed: '기본 기준(80/20 강도, 거리별 롱런)은 일반 권장치를 가정한 값이에요.'
};
export const COLLECTING = '데이터 수집 중';

export function statusText(s: BalanceStatus | null): string {
	return s ? STATUS_TEXT[s] : COLLECTING;
}

export function basisText(b: BalanceBasis | null): string {
	return b ? BASIS_TEXT[b] : '—';
}

/** 값 표시: 단위별 자릿수. 회복(기준선 대비)은 배수 대신 % 로. */
export function formatValue(v: number | null, axis: Pick<BalanceAxis, 'key' | 'unit'>): string {
	if (v == null) return '—';
	if (axis.key === 'recovery') return `${Math.round(v * 100)}%`;
	if (axis.key === 'load') return v.toFixed(2);
	if (axis.unit === '%') return `${v.toFixed(1)}%`;
	return `${v.toFixed(1)} ${axis.unit}`;
}

export function formatScore(s: number | null): string {
	return s == null ? '—' : String(Math.round(s));
}

/** 카드·figcaption 요약 한 줄: "품질 강도 부족, 나머지 균형". */
export function summarySentence(axes: BalanceAxis[]): string {
	const scored = axes.filter((a) => a.status != null);
	if (scored.length === 0) return COLLECTING;
	const off = scored.filter((a) => a.status !== 'balanced');
	const missing = axes.length - scored.length;
	const tail = missing > 0 ? ` (${missing}개 축 ${COLLECTING})` : '';
	if (off.length === 0) return `모든 축 균형${tail}`;
	const parts = off.map((a) => `${a.label} ${STATUS_TEXT[a.status as BalanceStatus]}`);
	const rest = scored.length > off.length ? ', 나머지 균형' : '';
	return `${parts.join(', ')}${rest}${tail}`;
}

/** 축 source 중 메트릭 상세 페이지가 있는 슬러그 → 링크 문구. (planned_workouts·daily_wellness 등 비메트릭 출처는 드릴 대상 아님) */
export const DRILL_LABEL: Record<string, string> = {
	marathon_shape: '마라톤 쉐이프',
	tids: '강도 분포(TIDS)',
	acwr: 'ACWR'
};

export interface DrillLink {
	slug: string;
	label: string;
	href: string;
}

/** 축의 현재/목표 값을 만든 메트릭 상세로 가는 링크 — 계산 기준일(computed_on, 없으면 as_of)로 연다. */
export function drillLinks(axis: Pick<BalanceAxis, 'source' | 'computed_on'>, asOf: string): DrillLink[] {
	return axis.source
		.filter((slug) => slug in DRILL_LABEL)
		.map((slug) => ({ slug, label: DRILL_LABEL[slug], href: metricDetailHref('', slug, axis.computed_on ?? asOf) }));
}

export interface BalanceRow {
	key: string;
	label: string;
	actual: string;
	target: string;
	basis: string;
	score: string;
	status: string;
	statusClass: string;
	mark: string;
	compare: string;
	reason: string | null;
	stale: boolean;
	drill: DrillLink[];
}

export function tableRows(d: TrainingBalance): BalanceRow[] {
	const prev = new Map((d.compare?.axes ?? []).map((a) => [a.key, a.score]));
	return d.axes.map((a) => ({
		key: a.key,
		label: a.label,
		actual: formatValue(a.actual, a),
		target: formatValue(a.target, a),
		basis: basisText(a.basis),
		score: formatScore(a.score),
		status: statusText(a.status),
		statusClass: a.status ? STATUS_CLASS[a.status] : 'text-fg-muted',
		mark: a.status ? STATUS_MARK[a.status] : '',
		compare: formatScore(prev.get(a.key) ?? null),
		reason: a.score == null ? (a.reason_text ?? COLLECTING) : null,
		stale: a.stale,
		drill: drillLinks(a, d.as_of)
	}));
}

/** 표 하단 주석: 서버 notes + 기본 기준을 쓴 축이 있으면 가정 안내. */
export function noteTexts(d: TrainingBalance): string[] {
	const codes = [...d.notes];
	if (d.axes.some((a) => a.basis === 'default_rule' && a.score != null)) codes.push('default_rule_assumed');
	return codes.map((c) => NOTE_TEXT[c]).filter((t): t is string => !!t);
}

export interface AuxMeta {
	label: string;
	slug: string;
	what: string;
	/** 산출 기준(기간·공식 요약) — 표에 항상 보이는 한 줄. 계산식을 바꾸면 함께 고친다. */
	method: string;
}
/** 표 하단 보조 지표 정의 — 라벨·메트릭 슬러그(상세 링크·ⓘ 설명)·한 줄 뜻·산출 기준. */
export const AUX_TERMS = {
	tsb: {
		label: 'TSB',
		slug: 'tsb',
		what: '훈련 스트레스 균형 = 체력(CTL) − 피로(ATL). 양수면 회복된 상태, 음수면 피로가 쌓인 상태예요.',
		method: '42일 부하 지수평균(CTL) − 7일 부하 지수평균(ATL)'
	},
	monotony: {
		label: '단조로움',
		slug: 'monotony',
		what: '주간 훈련량의 평균 ÷ 표준편차. 높을수록 매일 비슷하게 달려 변화가 적다는 뜻이에요.',
		method: '최근 7일 하루 부하(TRIMP, 휴식일은 0)의 평균 ÷ 표준편차'
	},
	tanda_required_km: {
		label: 'Tanda 필요 볼륨',
		slug: 'marathon_shape',
		what: 'Tanda 식으로 역산한, 마라톤 목표 페이스에 필요한 주간 거리예요.',
		method: '최근 8주 평균 페이스와 목표 페이스(마라톤 목표, 없으면 현재 VDOT)를 Tanda 식에 넣어 역산'
	},
	tids_pattern: {
		label: '강도 분포 패턴',
		slug: 'tids',
		what: '최근 훈련 강도 비율의 유형(예: 양극화·피라미드)이에요.',
		method: '최근 8주 러닝 시간을 마라톤 페이스 미만·마라톤~역치·역치 이상 3구간 비율로 분류'
	}
} as const satisfies Record<string, AuxMeta>;

export type AuxKey = keyof typeof AUX_TERMS;

export interface AuxRow extends AuxMeta {
	key: AuxKey;
	value: string;
	mono: boolean;
	/** 값의 산출 근거 한 줄(현재는 Tanda 만). */
	note: string | null;
}

/** 'Tanda 필요 볼륨' 기준 문구 — 목표 레이스 또는 현재 VDOT 의 마라톤 페이스. 근거가 없으면 null.
 *  서버 페이스는 초 단위 반올림이라 완주 기록으로 환산하지 않는다(몇십 초 어긋남). */
export function tandaNote(aux: TrainingBalance['aux']): string | null {
	const pace = aux.tanda_target_pace_s_km;
	if (aux.tanda_required_km == null || pace == null || !aux.tanda_basis) return null;
	const who = aux.tanda_basis === 'goal' ? '목표 레이스' : '현재 VDOT 마라톤';
	return `${who} 페이스 ${formatPace(pace)} 기준`;
}

const fixed = (v: number | null, d: number) => (v == null ? '—' : v.toFixed(d));

export function auxRows(aux: TrainingBalance['aux']): AuxRow[] {
	const values: Record<AuxKey, string> = {
		tsb: fixed(aux.tsb, 1),
		monotony: fixed(aux.monotony, 2),
		tanda_required_km: aux.tanda_required_km == null ? '—' : `${aux.tanda_required_km.toFixed(1)} km/주`,
		tids_pattern: aux.tids_pattern ?? '—'
	};
	return (Object.keys(AUX_TERMS) as AuxKey[]).map((key) => ({
		key,
		...AUX_TERMS[key],
		value: values[key],
		mono: key !== 'tids_pattern',
		note: key === 'tanda_required_km' ? tandaNote(aux) : null
	}));
}

/** 상세 링크·로더용 ?date= 파싱. YYYY-MM-DD 가 아니면 null(오늘). */
export function parseDateParam(raw: string | null): string | null {
	return raw && /^\d{4}-\d{2}-\d{2}$/.test(raw) ? raw : null;
}
