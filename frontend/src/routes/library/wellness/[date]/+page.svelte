<script lang="ts">
	import PageHead from '$lib/components/ui/PageHead.svelte';
	// S5 — 웰니스 일 상세(/library/wellness/:date). 헤드라인·근거 칩·준비도·수면·핵심 카드·30일 추세.
	// 등급·임계값은 서버가 준다(프론트 상수 없음). 날짜 이동은 모두 replace.
	import { base } from '$app/paths';
	import { goto } from '$app/navigation';
	import { statusColorVar } from '$lib/statusColor';
	import { dateLabel, movedNotice } from '$lib/wellnessDay';
	import WellnessDateBar from '$lib/components/WellnessDateBar.svelte';
	import WellnessSleep from '$lib/components/WellnessSleep.svelte';
	import WellnessCores from '$lib/components/WellnessCores.svelte';
	import WellnessTrends from '$lib/components/WellnessTrends.svelte';
	import MetricTerm from '$lib/components/MetricTerm.svelte';
	import SourceBadge from '$lib/components/SourceBadge.svelte';
	import ProviderBadge from '$lib/components/ProviderBadge.svelte';
	import { metricDetailHref } from '$lib/metricDetail';
	import { termInfo } from '$lib/metricTerms';
	import type { WellnessDayPageData } from './+page';

	let { data }: { data: WellnessDayPageData } = $props();
	const d = $derived(data.detail);

	const go = (date: string | null) =>
		date && goto(`${base}/library/wellness/${date}`, { replaceState: true, keepFocus: true });

	let startX = 0;
	let startY = 0;
	function onTouchStart(e: TouchEvent) {
		startX = e.touches[0].clientX;
		startY = e.touches[0].clientY;
	}
	function onTouchEnd(e: TouchEvent) {
		const dx = e.changedTouches[0].clientX - startX;
		const dy = e.changedTouches[0].clientY - startY;
		if (Math.abs(dx) < 60 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
		go(dx > 0 ? d.nav.prev : d.nav.next);
	}
	const nearest = $derived(d.nav.prev ?? d.nav.next);
	const moved = $derived(movedNotice(data.movedFrom, d.date));
	const vitals = $derived(
		[
			{ label: '체중', column: 'weight_kg', text: d.core.weight_kg != null ? `${d.core.weight_kg.toFixed(1)}kg` : null },
			{ label: '활동 칼로리', column: 'active_calories', text: typeof d.core.active_calories === 'number' ? `${Math.round(d.core.active_calories)}kcal` : null }
		].filter((v) => v.text != null)
	);
</script>

<PageHead title={`${dateLabel(data.date)} 웰니스`} heading={null} />

<div ontouchstart={onTouchStart} ontouchend={onTouchEnd} role="presentation">
	<WellnessDateBar detail={d} />
	{#if moved}<p class="mx-4 mt-2 rounded-lg bg-surface-3 px-3 py-2 text-xs text-fg-secondary" data-testid="wellness-moved">{moved}</p>{/if}

	{#if !d.has_record}
		<section class="flex flex-col items-center gap-3 px-4 py-16 text-center">
			<p class="text-lg text-fg-secondary">{dateLabel(data.date)} 웰니스 기록이 없어요</p>
			{#if nearest}
				<button
					type="button"
					class="min-h-11 rounded-lg border border-border-subtle bg-surface-2 px-4 py-2 text-sm text-fg-secondary"
					onclick={() => go(nearest)}>가까운 기록({dateLabel(nearest)})으로 이동</button
				>
			{/if}
		</section>
	{:else}
		{#if d.headline}
			<section class="px-4 pt-4" aria-label="요약">
				<p class="text-base font-semibold leading-snug" style="color:{statusColorVar(d.headline.status)}">
					{d.headline.text}
				</p>
				{#if d.readiness.utrs}
					<p class="mt-1 text-xs text-fg-muted" data-testid="readiness-evidence">
						<a href={metricDetailHref(base, 'utrs', data.date)} class="tap-min underline">근거 보기</a>
						{#if d.readiness.utrs.inputs?.length}
							· {d.readiness.utrs.inputs.map((i) => `${i.key} ${Math.round(i.value)}`).join(' · ')}
						{/if}
						{#if d.readiness.utrs.algo_version}· 계산 v{d.readiness.utrs.algo_version}{/if}
					</p>
				{/if}
				{#if d.headline.reasons.length}
					<ul class="mt-2 flex flex-wrap gap-1.5">
						{#each d.headline.reasons as r (r.slug)}
							<li>
								<a
									href={metricDetailHref(base, r.slug, data.date)}
									class="inline-block rounded-full border border-border-subtle px-3 py-1 text-xs text-fg-secondary"
									>{r.chip}</a
								>
							</li>
						{/each}
					</ul>
				{/if}
			</section>
		{/if}

		<section class="grid grid-cols-2 gap-2 px-4 pt-4" aria-label="준비도">
			{#each [['utrs', 'UTRS'], ['cirs', 'CIRS']] as const as [key, label] (key)}
				{@const r = d.readiness[key]}
				<a href={metricDetailHref(base, key, data.date)} class="rounded-xl bg-surface-2 p-3">
					<span class="text-xs text-fg-muted">{label}</span>
					{#if r}
						<p class="mt-1 font-mono text-2xl font-semibold leading-none" style="color:{statusColorVar(r.status)}">
							{Math.round(r.value)}
						</p>
						<p class="mt-1 text-xs text-fg-muted">{r.status_label}</p>
						<p class="mt-1">{#if r.provider?.startsWith('runpulse')}<SourceBadge kind="calc" detail={r.algo_version ? `계산 v${r.algo_version}` : undefined} />{:else}<ProviderBadge provider={r.provider} />{/if}</p>
					{:else}
						<p class="mt-1 text-sm text-fg-muted">데이터 수집 중</p>
					{/if}
				</a>
			{/each}
			<p class="col-span-2 flex gap-3 text-[11px] text-fg-muted" data-testid="readiness-terms">
				{#each ['utrs', 'cirs'] as const as k (k)}<span>{termInfo(k)?.label}<MetricTerm slug={k} label={termInfo(k)?.label ?? k} /></span>{/each}
			</p>
		</section>

		{#if d.sleep}
			<section class="px-4 pt-4" aria-label="수면">
				<WellnessSleep sleep={d.sleep} providers={d.providers} date={data.date} meanN={d.baselines?.sleep_duration_sec?.n ?? null} />
			</section>
		{/if}

		<section class="px-4 pt-4" aria-label="핵심 지표">
			<WellnessCores detail={d} />
			{#if vitals.length}
				<ul class="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs text-fg-muted">
					{#each vitals as v (v.column)}
						<li class="flex items-center gap-1">{v.label} {v.text} <ProviderBadge provider={d.providers?.[v.column]} /></li>
					{/each}
				</ul>
			{/if}
		</section>
	{/if}

	<div class="pt-4"><WellnessTrends trend={data.trend} /></div>
</div>
