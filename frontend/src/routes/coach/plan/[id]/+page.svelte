<script lang="ts">
	import AdherenceReviewCard from '$lib/components/AdherenceReviewCard.svelte';
	import PageHead from '$lib/components/ui/PageHead.svelte';
	// 03e-coach.md 5-F — 플랜 상세: 진행 중인 훈련 플랜.
	import type { PlanDetailPageData } from './+page';
	import { formatDuration, formatPaceRange, weekProgressLabel, workoutLabel } from '$lib/format';
	import { base } from '$app/paths';
	import { PLAN_NEW } from '$lib/ctaRoutes';
	import { inlineConfirm } from '$lib/overlay';
	import Icon from '$lib/components/Icon.svelte';
	import AdjustmentCard from '$lib/components/plan/AdjustmentCard.svelte';
	import PlanBaselineStrip from '$lib/components/plan/PlanBaselineStrip.svelte';
	import SourceBadge from '$lib/components/SourceBadge.svelte';
	import { invalidate, invalidateAll } from '$app/navigation';
	import ErrorState from '$lib/components/ErrorState.svelte';
	import PlanWeeksTable from '$lib/components/plan/PlanWeeksTable.svelte';
	import RowActionButton from '$lib/components/plan/RowActionButton.svelte';
	import UserAdjustmentLine from '$lib/components/plan/UserAdjustmentLine.svelte';
	import PlanAdaptationSection from '$lib/components/plan/PlanAdaptationSection.svelte';
	import Skeleton from '$lib/components/Skeleton.svelte';
	import type { PlannedWorkout, PlanAdaptation, PlanWeeks, ReplanEntry, TodaysAdjustment } from '$lib/types';
	import type { LoadResult } from '$lib/loadFailure';
	import { undoReplan } from '$lib/api/plan';
	import { anchorLabel, undoUntilLabel } from '$lib/replanView';
	import { ctlBar } from '$lib/planDetailView';
	import { createStreamFollower } from '$lib/streamed';

	let baselineLinked = $state(false);
	let undoBusy = $state(false);
	let confirmUndo = $state<number | null>(null);
	async function undoLast(id: number) {
		undoBusy = true;
		confirmUndo = null;
		try {
			await undoReplan(id);
			await invalidateAll();
		} finally {
			undoBusy = false;
		}
	}

	let { data }: { data: PlanDetailPageData } = $props();

	// P-25 — 로더가 기다리지 않은 보조 데이터. 같은 플랜 다시 읽기 중엔 이전 값 유지, 다른 플랜이면 자리 표시로.
	type Streamed<T> = { ready: boolean; value: T | null | undefined };
	const blank = <T,>(): Streamed<T> => ({ ready: false, value: undefined });
	let adj = $state<Streamed<TodaysAdjustment>>(blank());
	let entry = $state<Streamed<ReplanEntry>>(blank());
	let weeksR = $state<Streamed<LoadResult<PlanWeeks>>>(blank());
	let adaptR = $state<Streamed<LoadResult<PlanAdaptation>>>(blank());
	const followAdj = createStreamFollower<TodaysAdjustment | null>((value, ready) => (adj = { ready, value }));
	const followEntry = createStreamFollower<ReplanEntry | null>((value, ready) => (entry = { ready, value }));
	const followWeeks = createStreamFollower<LoadResult<PlanWeeks> | null>((value, ready) => (weeksR = { ready, value }));
	const followAdapt = createStreamFollower<LoadResult<PlanAdaptation> | null>((value, ready) => (adaptR = { ready, value }));
	const planKey = $derived(String(data.plan?.goal.id ?? ''));
	$effect(() => {
		const k = planKey;
		followAdj(k, data.adjustment);
		followEntry(k, data.replanEntry);
		followWeeks(k, data.weeks);
		followAdapt(k, data.adaptation);
	});

	const DAY_KO = ['월', '화', '수', '목', '금', '토', '일'];

	function dayLabel(dateStr: string): string {
		const d = new Date(dateStr + 'T00:00:00');
		return DAY_KO[d.getDay() === 0 ? 6 : d.getDay() - 1];
	}


	// 행 상태는 서버(week_compliance)의 날짜별 유효 계획·결과 라벨만 렌더한다 — 프론트에 판정 규칙 없음
	const STATUS_CLS: Record<string, string> = {
		excellent: 'text-semantic-green',
		good: 'text-semantic-teal',
		neutral: 'text-fg-secondary',
		caution: 'text-semantic-amber',
		poor: 'text-semantic-red'
	};
	const dayByDate = $derived(new Map((data.plan?.week?.days ?? []).map((d) => [d.date, d])));

	function statusOf(w: PlannedWorkout): { text: string; cls: string } | null {
		const d = dayByDate.get(w.date);
		if (!d?.effective) return null;
		if (d.effective.id !== w.id) return { text: '대체됨', cls: 'text-fg-muted' };
		if (d.state === 'pre_plan') return { text: '계획 전', cls: 'text-fg-muted' };
		if (!d.status_label) return null;
		return { text: (d.label === 'on_target' ? '✓ ' : '') + d.status_label, cls: STATUS_CLS[d.status ?? 'neutral'] };
	}

	function mondayOf(ds: string): string {
		const d = new Date(ds + 'T00:00:00');
		d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
		return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
	}

	const today = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);
	const weekKm = $derived(data.plan?.compliance?.volume?.planned_km ?? null);

	function isAlternative(w: PlannedWorkout): boolean {
		const d = dayByDate.get(w.date);
		return !!d?.effective && d.effective.id !== w.id;
	}
</script>

<PageHead title="플랜 상세" heading={null} />

<div class="flex flex-col">
	{#if data.errorMessage && !data.plan}
		<h1 class="sr-only">플랜 상세</h1>
		<div class="flex flex-col items-center gap-2 px-4 py-10 text-center">
			{#if data.planFailure && data.planFailure.kind !== 'not_found'}
				<ErrorState failure={data.planFailure} onRetry={() => invalidate('app:plan-active')} />
			{:else}
				<p class="text-fg-secondary">플랜을 불러올 수 없습니다</p>
				<p class="text-xs text-fg-muted">{data.errorMessage}</p>
			{/if}
			<a href="{base}/coach" class="tap-min mt-2 text-sm text-semantic-amber hover:underline">‹ 코치 홈</a>
		</div>
	{:else if data.plan}
		<!-- 헤더 -->
		<div class="border-b border-border-subtle px-4 py-4">
			<div class="mb-1 flex items-center gap-2">
				<a href="{base}{PLAN_NEW}" class="tap-min ml-auto text-xs text-fg-muted hover:underline" data-testid="plan-new-link">새 플랜</a>
				<a href="{base}/coach/plan?past=1" class="tap-min text-xs text-fg-muted hover:underline">지난 플랜</a>
			</div>
			<h1 class="text-base font-semibold">{data.plan.goal.name}</h1>
			{#if data.plan.goal.status === 'cancelled'}
				<span class="inline-block rounded-full bg-surface-3 px-2 py-0.5 text-xs text-fg-muted" data-testid="plan-cancelled-badge">취소된 플랜</span>
			{/if}
			<p class="text-sm text-fg-secondary">
				{weekProgressLabel(data.plan.week_index, data.plan.goal.plan_weeks)}
				{#if data.plan.goal.race_date}
					· 레이스 {data.plan.goal.race_date}
				{/if}
				{#if data.plan.goal.target_time_sec}
					· 목표 {formatDuration(data.plan.goal.target_time_sec)} <SourceBadge kind="user_input" />
				{/if}
			</p>
			{#if entry.value?.last}
				{@const last = entry.value.last}
				<p class="mt-2 text-xs text-fg-secondary">
					{anchorLabel(last.anchor_monday)}부터 다시 맞춘 일정이에요. {undoUntilLabel(last.anchor_monday)}까지 되돌릴 수 있어요.
					<button class="ml-1 min-h-11 underline" disabled={undoBusy} onclick={() => (confirmUndo = last.replan_id)}>되돌리기</button>
					{#if confirmUndo === last.replan_id}
						<span role="group" aria-label="되돌리기 확인" class="mt-1 flex flex-wrap items-center gap-2" data-testid="undo-confirm" use:inlineConfirm={{ onCancel: () => (confirmUndo = null) }}>
							<span>다시 맞추기 이전 일정으로 되돌립니다. 계속할까요?</span>
							<button class="min-h-11 font-medium underline" disabled={undoBusy} onclick={() => undoLast(last.replan_id)}>되돌리기 진행</button>
							<button class="min-h-11 underline" data-autofocus onclick={() => (confirmUndo = null)}>취소</button>
						</span>
					{/if}
				</p>
			{:else if entry.value?.eligible && !baselineLinked}
				<a href="{base}/coach/plan/replan" class="mt-2 inline-flex min-h-11 items-center text-xs text-semantic-amber hover:underline">남은 일정 다시 맞추기 · 훈련 방식 변경 →</a>
			{/if}

			<!-- CTL 현황 — 막대 기준은 최근 1년 최고(P-10) -->
			{#if data.plan.ctl_current != null}
				{@const bar = ctlBar(data.plan.ctl_current, data.plan.ctl_scale)}
				<div class="mt-3">
					<div class="mb-1 flex items-center justify-between text-xs text-fg-muted">
						<span>현재 CTL <SourceBadge kind="calc" detail={data.plan.ctl_as_of ? `${data.plan.ctl_as_of} 값` : undefined} />{#if bar} <span class="text-[11px]">· {bar.caption}</span>{/if}</span>
						<span class="font-medium text-fg-secondary">{Math.round(data.plan.ctl_current)}</span>
					</div>
					{#if bar}<div class="h-1.5 w-full overflow-hidden rounded-full bg-surface-3" data-testid="ctl-bar">
						<div class="h-full rounded-full bg-semantic-teal" style="width: {bar.pct}%"></div>
					</div>{/if}
				</div>
			{/if}

			{#if data.plan.baseline}
				<PlanBaselineStrip
					baseline={data.plan.baseline}
					raceDate={entry.value?.eligible ? data.plan.goal.race_date : null}
					{today}
					onBanner={(linked) => (baselineLinked = linked)}
				/>
			{/if}

			{#if data.plan.compliance && data.plan.compliance.sessions.total > 0}
				{@const c = data.plan.compliance}
				<p class="mt-2 flex flex-wrap gap-x-3 text-xs text-fg-muted">
					<span class="text-fg-muted">지금까지</span>
					<span>세션 <span class="font-mono font-medium text-fg-secondary">{c.sessions.done}/{c.sessions.total}일</span></span>
					{#if c.volume.pct != null}
						<span>볼륨 <span class="font-mono font-medium text-fg-secondary">{c.volume.actual_km}/{c.volume.planned_km}km {c.volume.pct}%</span></span>
					{/if}
					{#if c.quality.total > 0}
						<span>품질 세션 <span class="font-mono font-medium text-fg-secondary">{c.quality.done}/{c.quality.total}</span></span>
					{/if}
				</p>
			{/if}
		</div>

		<!-- 오늘 조정 제안·적용 (ADR-035) -->
		{#if adj.value?.adjustment}
			<AdjustmentCard
				initial={adj.value.state}
				initialAdj={adj.value.adjustment}
				via="plan"
				onChange={() => invalidateAll()}
			/>
		{/if}

		<AdherenceReviewCard />

		<!-- 이번 주 워크아웃 목록 -->
		<div class="border-b border-border-subtle px-4 py-3">
			<h2 class="mb-2 text-xs uppercase tracking-wide text-fg-muted">{data.plan.week_basis?.label ?? '이번 주'}</h2>
			{#if data.plan.workouts.length === 0}
				<p class="text-sm text-fg-muted">이번 주 워크아웃이 없습니다.</p>
			{:else}
				<ul class="divide-y divide-border-subtle">
					{#each data.plan.workouts as w (w.id)}
						{@const st = statusOf(w)}
						<li class="flex items-start" class:opacity-50={isAlternative(w)}>
							<a
								href="{base}/coach/plan/{data.plan.goal.id}/session/{w.date}"
								class="flex min-w-0 flex-1 items-start gap-3 py-2.5 hover:bg-surface-2"
							>
								<span class="w-6 shrink-0 text-center text-xs text-fg-muted"
									>{dayLabel(w.date)}</span
								>
								<div class="min-w-0 flex-1">
									<div class="flex items-center gap-2">
										<span class="text-sm font-medium">
											{workoutLabel(w.workout_type)}
										</span>
										{#if w.distance_km}
											<span class="text-xs text-fg-muted">{w.distance_km}km</span>
										{/if}
										{#if formatPaceRange(w.target_pace_min, w.target_pace_max)}
											<span class="text-xs text-fg-muted"
												>{formatPaceRange(w.target_pace_min, w.target_pace_max)}</span
											>
										{/if}
									</div>
									{#if w.description}
										<p class="mt-0.5 text-xs text-fg-secondary">{w.description}</p>
									{/if}
									<UserAdjustmentLine workout={w} />
								</div>
								{#if st}
									<span class="shrink-0 text-xs {st.cls}">{st.text}</span>
								{/if}
							</a>
							<RowActionButton
								workout={w}
								{today}
								via="plan"
								{weekKm}
								crsPending={w.date === today && ['proposed', 'accepted'].includes(adj.value?.state ?? '')}
								onChange={() => invalidateAll()}
							/>
						</li>
					{/each}
				</ul>
			{/if}
		</div>

		{#if !weeksR.ready}
			<div class="px-4 py-3" aria-busy="true" data-testid="plan-weeks-skeleton">
				<span class="sr-only">주차별 계획을 불러오는 중</span>
				<Skeleton kind="chart" />
			</div>
		{:else if weeksR.value && !weeksR.value.ok}
			<div class="px-4 py-2"><ErrorState compact message="주차별 계획을 불러오지 못했어요" failure={weeksR.value.failure} onRetry={() => invalidate('app:plan-active')} /></div>
		{:else if weeksR.value?.ok}
			<PlanWeeksTable weeks={weeksR.value.data.weeks} currentWeek={data.plan.workouts[0]?.date ? mondayOf(data.plan.workouts[0].date) : ''} />
		{/if}

		<PlanAdaptationSection ready={adaptR.ready} result={adaptR.value} onRetry={() => invalidate('app:plan-active')} />
	{/if}
</div>

