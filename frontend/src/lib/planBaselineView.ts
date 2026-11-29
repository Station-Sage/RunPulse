// 플랜 헤더 '기준 상태 → 현재' 문구(AUD-dd4c72). 임계 판정은 서버(plan_baseline). 테스트: tests/planBaselineView.test.mjs
import type { PlanBaseline } from './types/index';
import type { PlanAdvisory } from './replanBanner.ts';

const LABEL = { ctl: 'CTL', vdot: 'VDOT' } as const;
const signed = (v: number) => (v === 0 ? '±0' : `${v > 0 ? '+' : '−'}${Math.abs(v).toFixed(1)}`);

export function baselineTitle(b: PlanBaseline): string {
	const [, m, d] = b.as_of.split('-').map(Number);
	return `${m}월 ${d}일 ${b.source === 'replan' ? '재계획' : '목표 생성'} 시점 대비`;
}

export interface BaselineRow {
	key: 'ctl' | 'vdot';
	label: string;
	text: string;
	drifted: boolean;
}

export function baselineRows(b: PlanBaseline): BaselineRow[] {
	return b.items.map((i) => {
		const now = i.current != null ? i.current.toFixed(1) : '—';
		const text = i.base == null || i.delta == null
			? `기준값 없음 · 현재 ${now}`
			: `${i.base.toFixed(1)} → ${now} (${signed(i.delta)})`;
		return { key: i.key, label: LABEL[i.key], text, drifted: i.drifted };
	});
}

/** 차이가 크면 기존 ReplanBanner 에 넘길 안내. 아니면 null. */
export function baselineAdvisory(b: PlanBaseline, raceDate: string | null): PlanAdvisory | null {
	if (!b.drifted) return null;
	const names = b.items.filter((i) => i.drifted).map((i) => LABEL[i.key]).join('·');
	return { code: 'REPLAN', severity: 'info', text: `계획 기준 시점보다 ${names} 차이가 커졌어요. 남은 일정을 다시 맞춰 볼 수 있어요.`, link: { race_date: raceDate } };
}
