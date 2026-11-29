/** 전문 용어(ⓘ) 한 줄 설명 사전 + 월간 주별 요약 수치의 드릴 링크. MetricTerm 의 fallback 과 WeekDigestList 가 쓴다. */

export interface TermInfo {
	label: string;
	what: string;
}

/** slug → 라벨·한 줄 설명. slug 는 /library/metrics/[slug] 와 같다. */
export const METRIC_TERMS: Record<string, TermInfo> = {
	ctl: { label: 'CTL', what: '체력(Chronic Training Load) — 최근 6주쯤의 훈련 부하를 지수 평균한 값. 높을수록 꾸준히 쌓인 체력이에요.' },
	atl: { label: 'ATL', what: '피로(Acute Training Load) — 최근 1주쯤의 훈련 부하를 지수 평균한 값. 높을수록 피로가 쌓였어요.' },
	tsb: { label: 'TSB', what: '훈련 스트레스 균형 = 체력(CTL) − 피로(ATL). 양수면 회복된 상태, 음수면 피로가 쌓인 상태예요.' },
	utrs: { label: 'UTRS', what: '오늘 훈련 준비도 점수(0–100). 수면·HRV·부하를 합쳐 계산해요.' },
	cirs: { label: 'CIRS', what: '부상 위험 점수. 높을수록 부하가 급격히 늘어 부상 위험이 커요.' },
	monotony: { label: '단조로움', what: '주간 훈련량의 평균 ÷ 표준편차. 높을수록 매일 비슷하게 달려 변화가 적다는 뜻이에요.' },
	sleep_score: { label: '수면', what: '기기가 산출한 수면 점수(0–100).' }
};

export function termInfo(slug: string): TermInfo | null {
	return METRIC_TERMS[slug] ?? null;
}

export interface WeekLinkInput {
	week_start: string;
	week_end: string;
}

export interface WeekLinks {
	/** 해당 주 활동 목록(러닝 횟수·최장·거리). */
	activities: string;
	ctl: string;
	tsb: string;
	sleep: string;
}

/** 주별 요약 수치의 이동 경로. 메트릭 상세는 그 주 마지막 날(week_end) 기준으로 연다. */
export function weekLinks(base: string, w: WeekLinkInput): WeekLinks {
	const q = `?date=${w.week_end}`;
	return {
		activities: `${base}/library/activities?from=${w.week_start}&to=${w.week_end}`,
		ctl: `${base}/library/metrics/ctl${q}`,
		tsb: `${base}/library/metrics/tsb${q}`,
		sleep: `${base}/library/metrics/sleep_score${q}`
	};
}
