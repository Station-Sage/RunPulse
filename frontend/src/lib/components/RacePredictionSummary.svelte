<script lang="ts">
	// 허브 ①②: 목표 헤더 + 예측 vs 목표 격차 + 90일 추이(design 10-today §3 ①②).
	import type { RaceHubGoal, RaceHubPrediction } from '$lib/types';
	import TrendChart from './TrendChart.svelte';
	import { rangeLabel, confidenceLabel } from '$lib/predictionCompare';
	import { countdownLabel, distanceLabel, gapVerdict, predictionDrillSlug, requiredImprovement, trendDelta } from '$lib/raceHub';
	import { openDrill } from '$lib/drillStack';
	import { formatDuration } from '$lib/format';

	let { goal, pred }: { goal: RaceHubGoal; pred: RaceHubPrediction | null } = $props();

	const TONE_CLASS: Record<string, string> = {
		ahead: 'text-semantic-green',
		on: 'text-semantic-teal',
		behind: 'text-semantic-amber',
		unknown: 'text-fg-muted font-normal text-xs'
	};
	const verdict = $derived(pred ? gapVerdict(pred.gap_sec) : null);
	const selfRow = $derived(pred?.compare?.rows.find((r) => r.key === 'self') ?? null);
	const need = $derived(pred ? requiredImprovement(pred.gap_sec, pred.value_sec, selfRow?.confidence) : null);
	const delta = $derived(pred ? trendDelta(pred.history) : null);
	const drillSlug = $derived(predictionDrillSlug(pred?.bucket));
	// T-10: 수십 초 흔들림이 큰 변화처럼 보이지 않게 y 최소 폭을 거리별로 둔다(풀 10분·하프 6분·그 외 4분).
	const distanceSpan = (km: number | null) => (km != null && km >= 40 ? 600 : km != null && km >= 20 ? 360 : 240);
</script>

<section aria-label="레이스 예측 요약" class="flex flex-col gap-3 rounded-lg border border-border-subtle bg-surface-2 p-4">
	<div class="flex items-center gap-3">
		<span class="font-mono text-4xl font-bold leading-none">{countdownLabel(goal.days_left)}</span>
		<div class="flex min-w-0 flex-1 flex-col">
			<span class="truncate text-sm font-medium">{goal.name ?? distanceLabel(goal.distance_km)}</span>
			<span class="text-xs text-fg-muted"
				>{goal.race_date} · {distanceLabel(goal.distance_km)}{goal.weeks_left > 0 ? ` · ${goal.weeks_left}주 남음` : ''}</span
			>
		</div>
	</div>

	<div class="grid grid-cols-2 gap-3">
		<div class="flex flex-col gap-0.5">
			<span class="text-xs text-fg-muted">예측 기록</span>
			{#if pred && drillSlug}
				<button type="button" class="min-h-11 text-left font-mono text-2xl font-bold hover:text-fg-secondary" data-testid="pred-drill" aria-label="예측 기록 계산 근거 보기" onclick={() => openDrill(drillSlug)}>{formatDuration(pred.value_sec)} <span class="text-xs font-normal text-fg-muted">근거 ›</span></button>
			{:else}
				<span class="font-mono text-2xl font-bold">{pred ? formatDuration(pred.value_sec) : '예측 수집 중'}</span>
			{/if}
		</div>
		<div class="flex flex-col gap-0.5">
			<span class="text-xs text-fg-muted">목표</span>
			{#if goal.target_time_sec != null}
				<span class="font-mono text-2xl font-bold">{formatDuration(goal.target_time_sec)}</span>
			{:else}
				<span class="font-mono text-lg text-fg-muted">미설정</span>
			{/if}
		</div>
	</div>

	{#if verdict}
		{#if drillSlug}
			<button type="button" class="min-h-11 text-left text-sm font-medium {TONE_CLASS[verdict.tone]}" data-testid="gap-drill" onclick={() => openDrill(drillSlug)}>{verdict.label} ›</button>
		{:else}
			<p class="text-sm font-medium {TONE_CLASS[verdict.tone]}">{verdict.label}</p>
		{/if}
		{#if need}<p class="text-xs text-fg-muted" data-testid="required-improvement">{need.label}</p>{/if}
	{/if}

	{#if selfRow && (rangeLabel(selfRow) || confidenceLabel(selfRow.confidence))}
		{@const rangeText = `${rangeLabel(selfRow) ? `모델 범위 ${rangeLabel(selfRow)}` : ''}${rangeLabel(selfRow) && confidenceLabel(selfRow.confidence)
			? ' · '
			: ''}${confidenceLabel(selfRow.confidence) ? `신뢰도 ${confidenceLabel(selfRow.confidence)}` : ''} · 15℃ 기준`}
		{#if drillSlug}
			<button type="button" class="min-h-11 text-left text-xs text-fg-muted hover:text-fg-secondary" data-testid="range-drill" onclick={() => openDrill(drillSlug)}>{rangeText} ›</button>
		{:else}
			<p class="text-xs text-fg-muted">{rangeText}</p>
		{/if}
	{/if}

	{#if pred && pred.history.length > 1}
		<div class="flex flex-col gap-1 border-t border-border-subtle pt-3">
			<div class="flex items-baseline justify-between">
				<span class="text-xs text-fg-muted">예측 기록 추이 · 최근 90일</span>
				{#if delta}<span class="text-xs {delta.deltaSec < -30 ? 'text-semantic-green' : 'text-fg-muted'}">{delta.label}</span>{/if}
			</div>
			<TrendChart
				series={[{ key: 'pred', label: '예측', color: 'var(--color-semantic-teal)', points: pred.history }]}
				height={72}
				formatValue={(v) => formatDuration(Math.round(v))}
				yStep={60}
				yMinSpan={distanceSpan(goal.distance_km)}
			/>
		</div>
	{/if}
</section>
