import { apiFetch } from './client';

export interface StoryChip {
	label: string;
	value: number | null;
	drill: { scope_type: string; scope_id: string; metric: string } | null;
	/** 지표 칩(CTL)의 지표 slug — 없으면 null. 이전 응답엔 없을 수 있다. */
	slug?: string | null;
	/** 활동 칩(최장 거리)의 활동 id — 없으면 null. 이전 응답엔 없을 수 있다. */
	activity_id?: number | null;
}
export interface StoryCompare {
	key: string;
	label: string;
	value: number;
	prev: number;
	delta_pct: number;
	/** 근거 활동 목록 범위(이전 기간 끝은 같은 일수로 잘린 값). 이전 응답엔 없을 수 있다. */
	range?: { from: string; to: string; prev_from: string; prev_to: string };
}
export interface StoryIntensity {
	status: 'ok' | 'insufficient';
	z12_pct?: number;
	z3_pct?: number;
	z45_pct?: number;
	activities?: number;
	zone_basis?: { provider: string; basis: 'intervals_zones' | 'device_zones' }[];
}
export interface StoryData {
	period: { id: string; label: string; start: string; end: string; prev: string; next: string | null };
	paragraph: string;
	/** 문단 출처(ADR-059) — 'ai' 면 AI 가 다듬은 문단(AiMark 표시). 이전 응답엔 없을 수 있다. */
	paragraph_source?: 'ai' | 'rule';
	chips: StoryChip[];
	compare: StoryCompare[];
	/** 진행 중인 기간을 같은 일수로 비교했을 때 안내 문구(M-14), 아니면 null. */
	compare_basis?: string | null;
	/** 아직 오지 않은 기간(M-16). */
	is_future?: boolean;
	intensity: StoryIntensity | null;
	key_sessions: { id: number; name: string; date: string; distance_km: number }[];
	risk_peak: { slug: string; value: number; date: string; status?: string | null; status_label?: string | null } | null;
	milestones: { id?: number; type?: string; title?: string; label?: string; achieved_date?: string; date?: string; detail?: string | null }[];
}

export const getStory = (period: string) =>
	apiFetch<StoryData>(`/library/story/${encodeURIComponent(period)}`);
