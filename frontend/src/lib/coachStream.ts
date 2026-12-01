// Coach 답변 스트림 상태 기계(30-coach-chat design §6.2·§7.1) — SSE 이벤트를 화면 상태로 접는 순수 로직.
// phase: pending → working → streaming → done | fallback | error | cancelled. 네트워크 계층은 api/coachSse.ts.
// AI 작업을 기다리는 답은 서버가 저장된 작업 상태(wait: queued·working·stopping)를 보낸다 — 화면은 그대로 그린다(ADR-085).

export type StreamPhase = 'pending' | 'working' | 'streaming' | 'done' | 'fallback' | 'error' | 'cancelled';
export type WaitPhase = 'queued' | 'working' | 'stopping';

export interface StreamStage {
	key: string;
	label: string;
}

/** 서버의 작업 상태(stage 이벤트·메시지의 progress). */
export interface ServerProgress {
	phase: WaitPhase;
	label: string;
	/** 보낸 때부터 흐른 시간·상한(초). 서버가 알려 준 시점의 값. */
	elapsed_s?: number;
	limit_s?: number;
}

export interface StreamState {
	phase: StreamPhase;
	text: string;
	stages: StreamStage[];
	lastEventId: number;
	/** 폴백이 일어났음 — 이후 delta는 규칙 답변이다. */
	fallbackReason: string | null;
	/** error 단계의 서버 사유(reasonText 키). */
	errorReason: string | null;
	terminal: boolean;
	/** 서버 작업 상태. AI 작업이 없는 답(다른 AI·규칙)은 null. */
	wait: WaitPhase | null;
	/** 경과 시간 계산 기준 — 서버가 알려 준 경과(초)와 그것을 받은 시각(ms). */
	clock: { elapsed: number; limit: number; at: number } | null;
}

export const SLOW_MS = 20_000;
export const MAX_RECONNECTS = 3;
export const POLL_MS = 2_000;

export function initialStream(): StreamState {
	return {
		phase: 'pending', text: '', stages: [], lastEventId: 0,
		fallbackReason: null, errorReason: null, terminal: false, wait: null, clock: null
	};
}

type Json = Record<string, unknown>;

function upsertStage(stages: StreamStage[], key: string, label: string): StreamStage[] {
	const i = stages.findIndex((s) => s.key === key);
	if (i < 0) return [...stages, { key, label }];
	// 다시 온 단계는 맨 뒤로 — 화면은 마지막 단계를 보여 준다.
	return [...stages.slice(0, i), ...stages.slice(i + 1), { key, label }];
}

function isWaitPhase(v: unknown): v is WaitPhase {
	return v === 'queued' || v === 'working' || v === 'stopping';
}

/** 이벤트 하나를 반영한 새 상태. 이미 본 id(Last-Event-ID 재전송)와 종료 후 이벤트는 무시한다. */
export function applyEvent(state: StreamState, name: string, data: unknown, id?: number, now = Date.now()): StreamState {
	if (state.terminal) return state;
	if (id !== undefined && id <= state.lastEventId) return state;
	const next: StreamState = { ...state, lastEventId: id ?? state.lastEventId };
	const d = (data ?? {}) as Json;
	switch (name) {
		case 'stage':
			next.stages = upsertStage(state.stages, String(d.key ?? ''), String(d.label ?? ''));
			next.wait = isWaitPhase(d.phase) ? d.phase : null;
			if (typeof d.elapsed_s === 'number' && typeof d.limit_s === 'number') {
				next.clock = { elapsed: d.elapsed_s, limit: d.limit_s, at: now };
			} else if (next.wait === null) {
				next.clock = null;   // 다른 AI 로 넘어가면 10분 상한 표시를 거둔다
			}
			if (state.phase === 'pending') next.phase = 'working';
			break;
		case 'delta':
			next.text = state.text + String(d.text ?? '');
			next.phase = 'streaming';
			break;
		case 'error':
			if (d.status === 'fallback') {
				next.fallbackReason = (d.reason as string | null) ?? 'unknown';
				next.stages = [];
				next.text = '';
				next.wait = null;
				next.clock = null;
			} else {
				next.phase = 'error';
				next.errorReason = (d.reason as string | null) ?? 'internal';
				next.terminal = true;
			}
			break;
		case 'done': {
			const s = d.status as string;
			next.phase = s === 'fallback' || s === 'cancelled' || s === 'error' ? s : 'done';
			next.terminal = true;
			break;
		}
		default:
			break;
	}
	return next;
}

/** 처리 중인데 SLOW_MS 넘게 소식이 없으면 "느림" 안내. 대기·중단 중과 종료 상태에서는 없다. */
export function isSlow(state: StreamState, lastEventAt: number, now: number): boolean {
	if (state.terminal || state.wait === 'queued' || state.wait === 'stopping') return false;
	return now - lastEventAt >= SLOW_MS;
}

/** 연결이 끊긴 횟수 → 다음 행동. 3회 실패하면 폴링으로 내려간다. */
export function reconnectStep(failures: number): 'retry' | 'poll' {
	return failures >= MAX_RECONNECTS ? 'poll' : 'retry';
}

/** 지금 보여줄 단계 문구("◌ 데이터 확인 중: …") — 마지막 stage, 없으면 기본 문구. */
export function stageLine(state: StreamState): string {
	if (state.phase === 'pending') return '답변 준비 중…';
	const last = state.stages[state.stages.length - 1];
	if (state.wait === 'queued' && last?.label) return last.label;
	return last?.label ? `${last.label}…` : '답변 작성 중…';
}

function clockText(seconds: number): string {
	return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

/** "1:23 / 최대 10:00" — 상한이 있는 답(AI 작업)만, 없으면 null. */
export function elapsedLine(state: StreamState, now: number): string | null {
	const c = state.clock;
	if (!c || state.terminal || state.wait === 'stopping') return null;
	const elapsed = Math.min(c.limit, c.elapsed + Math.max(0, Math.floor((now - c.at) / 1000)));
	return `${clockText(elapsed)} / 최대 ${clockText(c.limit)}`;
}

/** 서버 메시지 status → 진행 중(스트림을 열어야 하는) 여부. */
export function isPendingStatus(status: string | undefined): boolean {
	return status === 'pending' || status === 'working';
}
