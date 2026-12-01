// 진행 중인 Coach 답변들의 실시간 상태 — 메시지별 StreamState + 느림/재연결 플래그·경과 시간 (design §6.2·§7.1).
// 종료(done/error) 이벤트가 오면 스트림을 닫고 서버 행을 다시 읽어 onSettled로 넘긴다.
import { applyEvent, elapsedLine, initialStream, isSlow, type ServerProgress, type StreamState } from './coachStream';
import { getMessage } from './api/coach';
import { openMessageStream, type StreamHandle } from './api/coachSse';
import type { ChatMessage } from './types';

export interface LiveEntry {
	stream: StreamState;
	slow: boolean;
	reconnecting: boolean;
	/** "1:23 / 최대 10:00" — 상한이 있는 답만. */
	elapsed: string | null;
}

export class CoachLive {
	entries = $state<Record<number, LiveEntry>>({});
	private handles = new Map<number, StreamHandle>();
	private lastEventAt = new Map<number, number>();
	private timer: ReturnType<typeof setInterval> | null = null;

	constructor(private onSettled: (message: ChatMessage) => void) {}

	/** pending 메시지의 스트림을 연다. 이미 보고 있으면 무시. progress 는 화면을 열 때 서버가 준 작업 상태. */
	watch(messageId: number, progress?: ServerProgress): void {
		if (this.handles.has(messageId)) return;
		const stream = progress ? applyEvent(initialStream(), 'stage', progress) : initialStream();
		this.entries[messageId] = { stream, slow: false, reconnecting: false, elapsed: elapsedLine(stream, Date.now()) };
		this.lastEventAt.set(messageId, Date.now());
		this.handles.set(
			messageId,
			openMessageStream(messageId, {
				onEvent: (name, data, id) => this.event(messageId, name, data, id),
				onReconnecting: (r) => this.patch(messageId, { reconnecting: r }),
				onPolled: (msg) => this.settle(messageId, msg),
				onProgress: (p) => this.event(messageId, 'stage', p)
			})
		);
		this.timer ??= setInterval(() => this.tick(), 1000);
	}

	private patch(id: number, p: Partial<LiveEntry>): void {
		const cur = this.entries[id];
		if (cur) this.entries[id] = { ...cur, ...p };
	}

	private event(id: number, name: string, data: unknown, eid?: number): void {
		const cur = this.entries[id];
		if (!cur) return;
		const stream = applyEvent(cur.stream, name, data, eid);
		if (stream === cur.stream) {
			this.patch(id, { reconnecting: false });
			return;
		}
		this.lastEventAt.set(id, Date.now());
		this.entries[id] = { ...cur, stream, slow: false, reconnecting: false, elapsed: elapsedLine(stream, Date.now()) };
		if (stream.terminal) void this.finish(id);
	}

	private async finish(id: number): Promise<void> {
		this.handles.get(id)?.close();
		try {
			this.settle(id, await getMessage(id));
		} catch {
			// 서버 행을 못 읽으면 스트림이 만든 화면 상태를 그대로 둔다.
			this.drop(id);
		}
	}

	private settle(id: number, msg: ChatMessage): void {
		this.drop(id);
		this.onSettled(msg);
	}

	private drop(id: number): void {
		this.handles.get(id)?.close();
		this.handles.delete(id);
		this.lastEventAt.delete(id);
		delete this.entries[id];
		if (this.handles.size === 0 && this.timer) {
			clearInterval(this.timer);
			this.timer = null;
		}
	}

	private tick(): void {
		const now = Date.now();
		for (const [id, e] of Object.entries(this.entries)) {
			const slow = isSlow(e.stream, this.lastEventAt.get(Number(id)) ?? now, now);
			const elapsed = elapsedLine(e.stream, now);
			if (slow !== e.slow || elapsed !== e.elapsed) this.patch(Number(id), { slow, elapsed });
		}
	}

	/** "계속 기다리기" — 느림 안내만 접고 20초를 다시 센다. 서버도 계속 기다린다. */
	keepWaiting(id: number): void {
		this.lastEventAt.set(id, Date.now());
		this.patch(id, { slow: false });
	}

	/** 중단을 요청했고 서버가 멈춤을 확인하는 중 — "중단됨"은 서버가 알려 준 뒤에. */
	stopping(id: number): void {
		const cur = this.entries[id];
		if (!cur || cur.stream.terminal) return;
		const stream = applyEvent(cur.stream, 'stage', { key: 'stopping', phase: 'stopping', label: '중단하는 중' });
		this.entries[id] = { ...cur, stream, slow: false, elapsed: null };
	}

	/** 사용자가 취소/대체했을 때 스트림만 정리한다(서버 행 갱신은 호출 쪽 몫). */
	stop(id: number): void {
		this.drop(id);
	}

	stopAll(): void {
		for (const id of [...this.handles.keys()]) this.drop(id);
	}
}
