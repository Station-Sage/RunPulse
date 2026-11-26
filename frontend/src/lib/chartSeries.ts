// 체력·피로·폼 차트 범례 정의 — 계열별 메트릭 slug·출처·계산식 요약. 범례가 이 정의로 드릴(openDrill)한다.
// 계산식 문구는 unlock.ts FORMULA 와 같은 설명을 쓴다(PMC calculator: src/metrics/pmc.py).
import { providerLabel } from './provider.ts';

export interface ChartSeriesDef {
	slug: 'ctl' | 'atl' | 'tsb';
	label: string;
	color: string;
	formula: string;
	source: string;
}

const SOURCE = providerLabel('runpulse:formula_v1');

export const FORM_CHART_SERIES: readonly ChartSeriesDef[] = [
	{ slug: 'ctl', label: '체력 CTL', color: 'var(--color-chart-ctl)', formula: '최근 42일 훈련부하의 지수가중 평균', source: SOURCE },
	{ slug: 'atl', label: '피로 ATL', color: 'var(--color-chart-atl)', formula: '최근 7일 훈련부하의 지수가중 평균', source: SOURCE },
	{ slug: 'tsb', label: '폼 TSB', color: 'var(--color-chart-tsb)', formula: 'CTL(만성 부하) − ATL(급성 부하)', source: SOURCE }
];

/** 범례 한 줄 요약 — "계산식 · 출처". */
export function seriesSummary(s: ChartSeriesDef): string {
	return `${s.formula} · ${s.source}`;
}

/** 드릴 토큰용 slug 조회. 모르는 계열이면 null. */
export function seriesBySlug(slug: string): ChartSeriesDef | null {
	return FORM_CHART_SERIES.find((s) => s.slug === slug) ?? null;
}
