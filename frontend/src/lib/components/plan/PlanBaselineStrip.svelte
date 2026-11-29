<script lang="ts">
	// 플랜 기준 시점의 체력 상태와 현재 차이(AUD-dd4c72). 차이가 크면 재계획 배너로 연결.
	import { base } from '$app/paths';
	import ReplanBanner from './ReplanBanner.svelte';
	import SourceBadge from '$lib/components/SourceBadge.svelte';
	import { baselineAdvisory, baselineRows, baselineTitle } from '$lib/planBaselineView';
	import { metricDetailHref } from '$lib/metricDetail';
	import { HIDDEN_KEY, isoWeekStart, replanBannerView } from '$lib/replanBanner';
	import type { PlanBaseline } from '$lib/types';

	let { baseline, raceDate, today, onBanner }: {
		baseline: PlanBaseline;
		/** 다시 맞출 수 있을 때만 대회일 — null 이면 배너는 문구만(링크 없음). */
		raceDate: string | null;
		today: string;
		/** 재계획 링크를 가진 배너가 보이는지 — 페이지가 같은 링크를 두 번 보이지 않게. */
		onBanner?: (linked: boolean) => void;
	} = $props();

	let hiddenWeek = $state<string | null>(typeof localStorage !== 'undefined' ? localStorage.getItem(HIDDEN_KEY) : null);
	const advisory = $derived(baselineAdvisory(baseline, raceDate));
	const banner = $derived(replanBannerView(advisory ? [advisory] : null, hiddenWeek, today, false));
	$effect(() => { onBanner?.(banner !== null && raceDate !== null); });
	function hide() {
		hiddenWeek = isoWeekStart(today);
		try { localStorage.setItem(HIDDEN_KEY, hiddenWeek); } catch { /* 저장소 사용 불가 */ }
	}
	const SLUG = { ctl: 'ctl', vdot: 'race_pred_vdot' } as const;
</script>

<div class="mt-3 text-xs" data-testid="plan-baseline">
	<p class="flex flex-wrap items-center gap-2 text-fg-muted">{baselineTitle(baseline)} <SourceBadge kind="calc" detail="해당 날짜의 지표 값(과거 재계산으로 달라질 수 있어요)" /></p>
	<ul class="mt-1 flex flex-wrap gap-x-4">
		{#each baselineRows(baseline) as r (r.key)}
			<li><a href={metricDetailHref(base, SLUG[r.key], baseline.as_of)} class="tap inline-flex items-center gap-1 underline decoration-dotted"><span class="text-fg-muted">{r.label}</span> <span class="font-mono {r.drifted ? 'text-semantic-amber' : 'text-fg-secondary'}">{r.text}</span></a></li>
		{/each}
	</ul>
	{#if banner}<ReplanBanner advisory={banner} onHide={hide} />{/if}
</div>
