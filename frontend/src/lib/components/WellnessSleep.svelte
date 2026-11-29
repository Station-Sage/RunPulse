<script lang="ts">
	// 수면 카드 — 점수·시간(30일 평균 대비)·단계 막대. 단계가 없으면 "단계 데이터 없음".
	// 카드 전체가 수면 점수 상세 링크(stretched link, AUD-f57640) — 안쪽 링크는 z-10 으로 위에 둔다.
	import { base } from '$app/paths';
	import { durDelta, fmtDur, mean30Basis, stageSegments, stageSlug } from '$lib/wellnessDay';
	import { metricDetailHref } from '$lib/metricDetail';
	import ProviderBadge from '$lib/components/ProviderBadge.svelte';
	import type { WellnessDetailData } from '$lib/types';

	let {
		sleep,
		date,
		meanN = null,
		providers = {}
	}: {
		sleep: NonNullable<WellnessDetailData['sleep']>;
		date: string;
		meanN?: number | null;
		providers?: NonNullable<WellnessDetailData['providers']>;
	} = $props();
	const segs = $derived(stageSegments(sleep.stages));
	const STAGE_BG: Record<string, string> = {
		deep: 'var(--color-series-1)',
		light: 'var(--color-surface-3)',
		rem: 'var(--color-semantic-teal)',
		awake: 'var(--color-semantic-amber)'
	};
	const delta = $derived(
		sleep.duration_sec != null && sleep.mean30_sec != null ? durDelta(sleep.duration_sec, sleep.mean30_sec) : null
	);
</script>

<section class="relative rounded-xl bg-surface-2 p-3" aria-label="수면">
	<div class="flex items-baseline justify-between">
		<a href={metricDetailHref(base, 'sleep_score', date)} class="text-xs text-fg-muted after:absolute after:inset-0 after:rounded-xl" data-testid="sleep-card-link">수면 <span aria-hidden="true">›</span></a>
		<span class="font-mono text-2xl font-semibold leading-none">{sleep.score ?? '—'}<span class="ml-1 text-xs font-normal text-fg-muted">점</span></span>
	</div>
	<p class="mt-2 flex items-center gap-2 font-mono text-lg"><a href={metricDetailHref(base, 'sleep_duration_sec', date)} class="tap relative z-10 inline-flex items-center">{fmtDur(sleep.duration_sec)}</a><ProviderBadge provider={providers.sleep_duration_sec} /></p>
	{#if sleep.score != null && providers.sleep_score !== providers.sleep_duration_sec}
		<p class="mt-1 flex items-center gap-1 text-[10px] text-fg-muted">점수 <ProviderBadge provider={providers.sleep_score} /></p>
	{/if}
	{#if delta != null}
		<p class="text-xs text-fg-muted">30일 평균 {fmtDur(sleep.mean30_sec)} 대비 {delta} <span>({mean30Basis(meanN)})</span></p>
	{/if}
	{#if segs.length > 0}
		<div class="mt-3 flex h-3 overflow-hidden rounded-full" role="img" aria-label="수면 단계 비율">
			{#each segs as s (s.key)}<div style="width:{s.pct}%;background:{STAGE_BG[s.key]}"></div>{/each}
		</div>
		<ul class="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs text-fg-secondary">
			{#each segs as s (s.key)}
				<li><span class="mr-1 inline-block h-2 w-2 rounded-full" style="background:{STAGE_BG[s.key]}"></span><a href={metricDetailHref(base, stageSlug(s.key), date)} class="relative z-10 inline-flex min-h-6 items-center">{s.label} {fmtDur(s.sec)}</a></li>
			{/each}
		</ul>
		<p class="mt-2 flex items-center gap-1 text-[10px] text-fg-muted">단계 <ProviderBadge provider={sleep.stages_provider} /></p>
	{:else}
		<p class="mt-3 text-xs text-fg-muted">단계 데이터 없음</p>
	{/if}
</section>
