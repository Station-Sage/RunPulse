<script lang="ts">
	import CtlEvidence from '$lib/components/CtlEvidence.svelte';
	import RowActionButton from '$lib/components/plan/RowActionButton.svelte';
	// 03a-today.md 1-A L2 "다음 세션 현황" — 구 Plan "보기" 흡수.
	import type { ActivePlan, TodaysAdjustment } from '$lib/types';
	import { weekProgressLabel, workoutLabel } from '$lib/format';
	import { base } from '$app/paths';
	import { planNewHref, roadmapLabel } from '$lib/planPrefill';
	import { planDetail, sessionDetail } from '$lib/ctaRoutes';
	import { sessionTargetParts } from '$lib/sessionTarget';
	import { adjustmentBadge } from '$lib/adjustmentView';
	import { invalidate } from '$app/navigation';
	import { swrEvict } from '$lib/loadCache';

	let {
		plan,
		adjustment,
		today,
		raceGoal = null
	}: {
		plan: ActivePlan | null;
		adjustment: TodaysAdjustment | { adjusted: false; adjustment_reason: null } | null;
		today: string;
		raceGoal?: { name: string; days_left: number; distance_km: number; race_date: string; target_time_sec: number | null } | null;
	} = $props();

	const DOW = ['일', '월', '화', '수', '목', '금', '토'];

	// 서버가 준 다음 세션(다음 주 포함) 우선, 없으면 이번 주 목록에서 찾는다
	const nextSession = $derived(
		plan?.next_session ??
			plan?.workouts
				.filter((w) => w.date >= today && w.workout_type !== 'rest' && !w.superseded && !w.completed)
				.sort((a, b) => a.date.localeCompare(b.date))[0] ??
			null
	);

	const targetParts = $derived(
		nextSession
			? sessionTargetParts({
					distance_m: nextSession.distance_km ? nextSession.distance_km * 1000 : null,
					pace_min: nextSession.target_pace_min,
					pace_max: nextSession.target_pace_max,
					zone: nextSession.target_hr_zone,
					zone_bpm: nextSession.zone_bpm
				})
			: []
	);

	function dayText(date: string): string {
		const diff = Math.round(
			(new Date(date + 'T00:00:00').getTime() - new Date(today + 'T00:00:00').getTime()) /
				86400000
		);
		if (diff === 0) return '오늘';
		if (diff === 1) return '내일';
		return `${date.slice(5)}(${DOW[new Date(date + 'T00:00:00').getDay()]})`;
	}

	const dayAdjustment = $derived(
		nextSession !== null && nextSession.date === today && adjustment !== null && 'state' in adjustment && adjustment.adjustment
			? adjustment
			: null
	);

	function refreshToday() {
		swrEvict('app:today');
		void invalidate('app:today');
	}
</script>

{#if plan === null}
	<div class="rounded-xl bg-surface-2 p-3">
		{#if raceGoal}
			<a href={planNewHref(base, raceGoal)} class="flex flex-col gap-1 rounded-xl border border-semantic-amber/40 bg-semantic-amber/10 p-3 hover:bg-semantic-amber/20">
				<span class="text-sm font-semibold">{raceGoal.name} D-{raceGoal.days_left} — {roadmapLabel(raceGoal.days_left)}</span>
				<span class="text-xs text-fg-secondary">목표 레이스 정보가 미리 채워집니다 →</span>
			</a>
		{:else}
			<p class="text-sm text-fg-secondary">활성 훈련 플랜이 없습니다</p>
			<p class="mt-1 text-xs text-fg-muted">위 ‘계획 만들기’에서 시작할 수 있어요</p>
		{/if}
	</div>
{:else if nextSession === null}
	<div class="rounded-xl bg-surface-2 p-3">
		<p class="mb-1 text-xs text-fg-muted">
			{plan.goal.name} · {weekProgressLabel(plan.week_index, plan.goal.plan_weeks)}<CtlEvidence ctl={plan.ctl_current} asOf={plan.ctl_as_of} {today} />
		</p>
		<p class="text-sm text-fg-secondary">이번 주 남은 세션이 없습니다</p>
	</div>
{:else}
	<div class="flex flex-col gap-2">
		<p class="text-xs text-fg-muted">
			{plan.goal.name} · {weekProgressLabel(plan.week_index, plan.goal.plan_weeks)}<CtlEvidence ctl={plan.ctl_current} asOf={plan.ctl_as_of} {today} />
		</p>

		<div class="rounded-xl bg-surface-2 p-3">
			<div class="flex items-start justify-between gap-2">
				<div class="flex-1">
					<div class="flex items-center gap-2">
						<span class="rounded-full bg-surface-3 px-2 py-0.5 text-xs text-fg-secondary"
							>{dayText(nextSession.date)}</span
						>
						<span class="text-sm font-medium">{workoutLabel(nextSession.workout_type)}</span>
						{#if targetParts.length > 0}
							<span class="text-xs text-fg-muted" data-testid="next-session-target">{targetParts.join(' · ')}</span>
						{/if}
					</div>
					{#if nextSession.description}
						<p class="mt-1 text-xs text-fg-secondary">{nextSession.description}</p>
					{/if}
				</div>
			</div>

			{#if dayAdjustment}
				{@const badge = adjustmentBadge(dayAdjustment.state)}
				{#if badge}
					<p class="mt-2 rounded-md bg-semantic-amber/10 px-2 py-1 text-xs text-semantic-amber" data-testid="next-adjustment-badge">{badge}</p>
				{/if}
			{/if}

			<div class="mt-2 flex gap-3">
				<a
					href="{base}{sessionDetail(plan.goal.id, nextSession.date)}"
					class="tap-min text-xs text-fg-secondary hover:text-fg-primary"
				>
					세션 상세 →
				</a>
				<a
					href="{base}{planDetail(plan.goal.id)}"
					class="tap-min text-xs text-fg-secondary hover:text-fg-primary"
				>
					전체 계획 보기 →
				</a>
				<RowActionButton
					workout={nextSession}
					{today}
					via="today"
					label="바꾸기"
					crsPending={dayAdjustment !== null && ['proposed', 'accepted'].includes(dayAdjustment.state ?? '')}
					onChange={refreshToday}
				/>
			</div>
		</div>
	</div>
{/if}
