<script lang="ts">
	// Coach 답변 말풍선 — 엔진 라벨, 폴백/AI 미설정/오류 배너, 근거 칩 (30-coach-chat design §7.2).
	import { base } from '$app/paths';
	import type { AnswerEvidence, ChatMessage } from '$lib/types';
	import ChatBody from '$lib/components/ChatBody.svelte';
	import EvidenceRow from './EvidenceRow.svelte';
	import { driftText } from '$lib/answerEvidence';
	import { bannerFor, fallbackText, hasFailedRetry, reasonText } from '$lib/coachEngine';
	import type { LiveEntry } from '$lib/coachLive.svelte';
	import StreamStatus from './StreamStatus.svelte';

	let {
		msg,
		regenerating = false,
		live,
		onEvidence,
		onRegenerate,
		onShowReason,
		onCancel,
		onKeepWaiting,
		onRuleAnswer
	}: {
		msg: ChatMessage;
		regenerating?: boolean;
		live?: LiveEntry;
		onEvidence: (ev: AnswerEvidence) => void;
		onRegenerate: (id: number) => void;
		onShowReason: (msg: ChatMessage) => void;
		onCancel?: (id: number) => void;
		onKeepWaiting?: (id: number) => void;
		onRuleAnswer?: (id: number) => void;
	} = $props();

	const engine = $derived(msg.engine);
	const banner = $derived(bannerFor(engine));
	const label = $derived(engine?.label ?? '');
	const retried = $derived(hasFailedRetry(engine)); // S4-88: 재시도로 성공한 답변도 실제 시도 목록을 열어 볼 수 있게
	const drift = $derived(driftText(msg.evidence));
</script>

<div class="flex justify-start">
	<div class="max-w-[80%] rounded-2xl rounded-bl-sm border border-border-subtle bg-surface-2 px-3 py-2 text-sm text-fg-primary">
		{#if live}
			{#if live.stream.text}
				<ChatBody content={live.stream.text} />
			{/if}
			<StreamStatus
				{live}
				onCancel={() => onCancel?.(msg.id)}
				onKeepWaiting={() => onKeepWaiting?.(msg.id)}
				onRuleAnswer={() => onRuleAnswer?.(msg.id)}
			/>
		{:else}
		<ChatBody content={msg.content} />
		{#if label && banner !== 'error' && banner !== 'cancelled'}
			<p class="mt-1 text-[11px] font-medium text-fg-secondary" data-testid="engine-label">{label}</p>
			{#if retried}
				<button type="button" class="inline-flex min-h-11 items-center text-[11px] underline text-fg-secondary"
					data-testid="attempts-link" onclick={() => onShowReason(msg)}>시도 기록 ›</button>
			{/if}
		{/if}

		{#if banner === 'fallback'}
			<div
				class="mt-2 rounded-lg border border-semantic-amber/40 bg-semantic-amber/10 px-3 py-2 text-xs text-fg-secondary"
				data-testid="fallback-banner"
			>
				{fallbackText(engine?.reason)}
				<div class="mt-1 flex flex-wrap gap-3">
					<button type="button" class="min-h-11 underline disabled:opacity-40" disabled={regenerating}
						data-testid="regenerate" onclick={() => onRegenerate(msg.id)}
					>{regenerating ? '다시 생성 중…' : 'AI로 다시 생성'}</button>
					<button type="button" class="min-h-11 underline" onclick={() => onShowReason(msg)}>원인 보기 ›</button>
				</div>
			</div>
		{:else if banner === 'rule_only'}
			<a href="{base}/data/settings/ai" class="mt-1 inline-flex min-h-11 items-center text-[11px] underline text-fg-secondary">AI 설정 ›</a>
		{:else if banner === 'error'}
			<div class="mt-1 text-xs" data-testid="failed-note">
				<p class="text-semantic-red">답변을 만들지 못했어요 ({reasonText(engine?.reason)})</p>
				<div class="flex flex-wrap gap-4 text-fg-secondary">
					<button type="button" class="min-h-11 underline disabled:opacity-40" data-testid="regenerate" disabled={regenerating}
						onclick={() => onRegenerate(msg.id)}>↻ 다시 시도</button>
					<button type="button" class="min-h-11 underline disabled:opacity-40" data-testid="rule-answer" disabled={regenerating}
						onclick={() => onRuleAnswer?.(msg.id)}>규칙 답변 받기</button>
					{#if engine?.attempts?.length}
						<button type="button" class="min-h-11 underline" onclick={() => onShowReason(msg)}>원인 보기 ›</button>
					{/if}
				</div>
			</div>
		{:else if banner === 'cancelled'}
			<p class="mt-1 text-[11px] text-fg-secondary" data-testid="cancelled-note">
				중단됨 ·
				<button type="button" class="underline" data-testid="regenerate" disabled={regenerating} onclick={() => onRegenerate(msg.id)}>↻ 다시 생성</button>
			</p>
		{/if}
		{#if msg.as_of}
			<p class="mt-0.5 text-[10px] text-fg-muted">{msg.as_of} 기준</p>
		{/if}
		{#if msg.during_recompute}
			<p class="mt-1 text-[11px] text-fg-secondary" data-testid="recompute-note">
				재계산 중에 만든 답 — 지표가 비어 있거나 바뀌는 중일 수 있어요
			</p>
		{/if}

		{#if msg.evidence && msg.evidence.length > 0}
			<EvidenceRow items={msg.evidence} legacy={msg.evidence_legacy} onOpen={onEvidence} />
		{/if}
		{#if drift}
			<p
				class="mt-2 rounded-lg border border-semantic-amber/40 bg-semantic-amber/10 px-3 py-1.5 text-xs text-fg-secondary"
				data-testid="drift-banner"
			>{drift}</p>
		{/if}
		{/if}
	</div>
</div>
