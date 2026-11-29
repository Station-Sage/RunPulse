<script lang="ts">
	import TextField from '$lib/components/ui/TextField.svelte';
	import PageHeader from '$lib/components/ui/PageHeader.svelte';
	// 03e-coach.md 5-G — 일일 세션 상세.
	import type { SessionDetailPageData } from './+page';
	import { saveSessionNote } from '$lib/api/plan';
	import { formatPaceRange, workoutLabel } from '$lib/format';
	import { base } from '$app/paths';
	import { invalidateAll } from '$app/navigation';
	import RowActionButton from '$lib/components/plan/RowActionButton.svelte';
	import AdjustmentCard from '$lib/components/plan/AdjustmentCard.svelte';
	import { noteAction } from '$lib/planDetailView';

	let { data }: { data: SessionDetailPageData } = $props();

	const DAY_KO = ['월', '화', '수', '목', '금', '토', '일'];

	function dayLabel(dateStr: string): string {
		const d = new Date(dateStr + 'T00:00:00');
		return DAY_KO[d.getDay() === 0 ? 6 : d.getDay() - 1];
	}

	let noteText = $state(data.session?.note ?? '');
	let savedNote = $state(data.session?.note ?? '');
	let noteSaving = $state(false);
	let noteSaved = $state<string | null>(null);
	let noteError = $state<string | null>(null);
	// P-16: 바뀐 게 있을 때만 저장, 비우고 저장하면 지우기
	const action = $derived(noteAction(noteText, savedNote));

	async function handleNoteSave() {
		const act = action;
		if (!act) return;
		noteSaving = true;
		noteError = null;
		try {
			await saveSessionNote(data.date, act === 'clear' ? '' : noteText);
			savedNote = act === 'clear' ? '' : noteText;
			noteSaved = act === 'clear' ? '지웠어요 ✓' : '저장됨 ✓';
			setTimeout(() => { noteSaved = null; }, 2000);
		} catch {
			noteError = '저장 실패. 다시 시도해 주세요.';
		} finally {
			noteSaving = false;
		}
	}
</script>

<PageHeader title="세션 상세" heading="세션 상세" back backLabel="플랜" fallback={`/coach/plan/${data.goalId}`} />

<div class="flex flex-col">
	{#if data.errorMessage && !data.session}
		<div class="flex flex-col items-center gap-2 px-4 py-10 text-center">
			<p class="text-fg-secondary">세션을 불러올 수 없습니다</p>
			<p class="text-xs text-fg-muted">{data.errorMessage}</p>
			<a href="{base}/coach/plan/{data.goalId}" class="tap-min mt-2 text-sm text-semantic-amber hover:underline">‹ 플랜 상세</a>
		</div>
	{:else if data.session}
		<!-- 헤더 -->
		<div class="border-b border-border-subtle px-4 py-4">
			<nav aria-label="경로" class="mb-1 flex items-center gap-1 text-xs text-fg-muted">
				<a href="{base}/coach" class="hover:underline">코치</a>
				<span>/</span>
				<a href="{base}/coach/plan/{data.session.goal.id}" class="hover:underline">{data.session.goal.name}</a>
				<span>/</span>
				<span>{data.session.week_index}주차 {dayLabel(data.date)}</span>
			</nav>
			{#if data.session.goal.status === 'cancelled'}
				<span class="mr-1 inline-block rounded-full bg-surface-3 px-2 py-0.5 text-xs text-fg-muted" data-testid="plan-cancelled-badge">취소된 플랜</span>
			{/if}
			{#if data.session.adjustment?.adjusted}
				<span class="inline-block rounded-full bg-semantic-amber/10 px-2 py-0.5 text-xs text-semantic-amber">상태 기반 조정</span>
			{/if}
		</div>

		<!-- 원래 계획 -->
		<div class="border-b border-border-subtle px-4 py-4">
			<h2 class="mb-2 text-xs uppercase tracking-wide text-fg-muted">원래 계획</h2>
			<p class="text-sm font-semibold">
				{workoutLabel(data.session.workout.workout_type)}
			</p>
			<div class="mt-1 flex flex-wrap gap-3 text-xs text-fg-secondary">
				{#if data.session.workout.distance_km}
					<span>{data.session.workout.distance_km}km</span>
				{/if}
				{#if formatPaceRange(data.session.workout.target_pace_min, data.session.workout.target_pace_max)}
					<span>{formatPaceRange(data.session.workout.target_pace_min, data.session.workout.target_pace_max)}</span>
				{/if}
				{#if data.session.workout.target_hr_zone}
					{@const zb = data.session.workout.zone_bpm}
					<span>Z{data.session.workout.target_hr_zone}{zb ? ` ${zb.lo}${zb.hi ? `~${zb.hi}` : '+'}bpm` : ''}</span>
				{/if}
			</div>
			{#if data.session.workout.description}
				<p class="mt-1.5 text-xs text-fg-secondary">{data.session.workout.description}</p>
			{/if}
			{#if data.session.workout.rationale}
				<p class="mt-1.5 text-xs text-fg-muted">왜 이 세션? {data.session.workout.rationale}</p>
			{/if}
		</div>

		<div class="flex justify-end border-b border-border-subtle px-4 py-1">
			<RowActionButton
				workout={data.session.workout}
				today={new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10)}
				via="session"
				label="이 세션 바꾸기"
				crsPending={['proposed', 'accepted'].includes(data.todaysAdj?.state ?? '')}
				onChange={() => invalidateAll()}
			/>
		</div>

		<!-- 조정 섹션 -->
		{#if data.todaysAdj?.adjustment}
			<AdjustmentCard initial={data.todaysAdj.state} initialAdj={data.todaysAdj.adjustment} via="session" onChange={() => invalidateAll()} />
		{/if}
		<div class="border-b border-border-subtle px-4 py-4">
			{#if data.session.adjustment?.adjusted}
				<h2 class="mb-2 text-xs uppercase tracking-wide text-fg-muted">오늘 상태 기반 조정</h2>
				<p class="text-sm font-semibold">
					{workoutLabel(data.session.adjustment.original_type)}
					<span class="font-normal text-fg-muted">→</span>
					{workoutLabel(data.session.adjustment.adjusted_type)}
				</p>
				{#if data.session.adjustment.adjustment_reason_parts.length > 0}
					<div class="mt-2 flex flex-wrap gap-1.5">
						{#each data.session.adjustment.adjustment_reason_parts as part}
							<span class="rounded-full bg-surface-3 px-2.5 py-0.5 text-xs text-fg-secondary">{part}</span>
						{/each}
					</div>
				{/if}
			{:else}
				<p class="text-sm text-fg-muted">조정 없음 — 계획대로 진행</p>
			{/if}
		</div>

		<!-- 세션 메모 -->
		<div class="px-4 py-4">
			<h2 class="mb-2 text-xs uppercase tracking-wide text-fg-muted">세션 메모</h2>
			<TextField
				label="세션 메모"
				labelHidden
				multiline
				class="w-full rounded-md border border-border-subtle bg-surface-2 px-3 py-2 text-sm text-fg-primary placeholder:text-fg-muted"
				rows={4}
				placeholder="세션 후 메모 입력..."
				bind:value={noteText}
			/>
			{#if noteError}
				<p class="mt-1 text-xs text-semantic-red">{noteError}</p>
			{/if}
			<div class="mt-2 flex items-center gap-2">
				<button
					class="min-h-11 rounded-md bg-semantic-teal px-4 py-1.5 text-sm font-medium text-fg-on-accent disabled:opacity-50"
					onclick={handleNoteSave}
					disabled={noteSaving || !action}
				>
					{#if noteSaving}저장 중...{:else if noteSaved}{noteSaved}{:else if action === 'clear'}메모 지우기{:else}저장{/if}
				</button>
			</div>
		</div>
	{/if}
</div>
