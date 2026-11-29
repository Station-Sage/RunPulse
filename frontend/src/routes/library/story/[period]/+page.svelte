<script lang="ts">
	import IconButton from '$lib/components/ui/IconButton.svelte';
	import PageHead from '$lib/components/ui/PageHead.svelte';
	import ToggleGroup from '$lib/components/ui/ToggleGroup.svelte';
	// S12 — 훈련 이야기(월·주). 문단·칩·직전 기간 비교·강도 분포·대표 세션·위험 최고·마일스톤.
	import { base } from '$app/paths';
	import { goto } from '$app/navigation';
	import type { StoryData } from '$lib/api/story';
	import { deltaPctText, isoWeekId, riskPeakText, storyScope, thisMonthId, zoneBasisText } from '$lib/storyPeriod';
	import { rangeListPath } from '$lib/activityFilters';
	import { providerLabel } from '$lib/provider';
	import type { ProviderKey } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';
	import AiMark from '$lib/components/AiMark.svelte';
	import { milestoneIconName } from '$lib/milestoneIcon';
	import { chipHref } from '$lib/storyChip';

	let { data }: { data: { story: StoryData } } = $props();
	const s = $derived(data.story);
	const scope = $derived(storyScope(s.period.id));
	const unitLabel = $derived(scope === 'week' ? '주' : scope === 'block' ? '블록' : '달');
	let copied = $state(false);

	const open = (id: string) => goto(`${base}/library/story/${id}`, { replaceState: true });
	const toMonth = () => open(s.period.end.slice(0, 7));
	const toWeek = () => open(isoWeekId(s.period.end));

	async function copyText() {
		const text = `${s.period.label}\n\n${s.paragraph}\n\n${s.chips.map((c) => c.label).join(' · ')}`;
		await navigator.clipboard.writeText(text);
		copied = true;
		setTimeout(() => (copied = false), 2000);
	}

	const bars = $derived(
		s.intensity?.status === 'ok'
			? [
					['Z1-2', s.intensity.z12_pct ?? 0, 'bg-zone-low'],
					['Z3', s.intensity.z3_pct ?? 0, 'bg-zone-mid'],
					['Z4-5', s.intensity.z45_pct ?? 0, 'bg-zone-high']
				]
			: []
	);
	const risk = $derived(s.risk_peak ? riskPeakText(s.risk_peak) : null);
	const zoneBasis = $derived(zoneBasisText(s.intensity, (p) => providerLabel(p as ProviderKey)));
</script>

<PageHead title={`${s.period.label} 훈련 이야기`} headingHidden />

<div class="mx-auto flex max-w-2xl flex-col gap-5 p-4">
	<header class="flex flex-col gap-2">
		<div class="flex items-center justify-between">
			<IconButton label="이전 {unitLabel}" onclick={() => open(s.period.prev)}>‹</IconButton>
			<div class="text-center">
				<div class="text-lg font-semibold text-fg-primary">{s.period.label}</div>
				<div class="text-xs text-fg-muted">{s.period.start} ~ {s.period.end}</div>
			</div>
			<IconButton label="다음 {unitLabel}" disabled={!s.period.next} onclick={() => s.period.next && open(s.period.next)} class="disabled:opacity-30">›</IconButton>
		</div>
		<ToggleGroup
			label="단위"
			class="flex gap-1 text-sm"
			items={[{ value: 'month', label: '월' }, { value: 'week', label: '주' }]}
			selected={scope === 'month' || scope === 'week' ? scope : null}
			onchange={(v) => (v === 'month' ? toMonth() : toWeek())}
		/>
	</header>

	{#if s.is_future}
		<div class="rounded border border-border-subtle p-4 text-sm text-fg-secondary" data-testid="story-future">
			<p>아직 오지 않은 기간이에요.</p>
			<a class="mt-2 inline-block text-semantic-teal underline" href="{base}/library/story/{thisMonthId()}">이번 달 이야기 보기</a>
		</div>
	{:else}
	<div class="rounded bg-surface-2 p-4" data-testid="story-paragraph">
		<p class="leading-relaxed text-fg-primary">{s.paragraph}</p>
		{#if s.paragraph_source === 'ai'}<p class="mt-1"><AiMark source={s.paragraph_source} /></p>{/if}
	</div>
	{/if}

	{#if s.chips.length}
		<div class="flex flex-wrap gap-2">
			{#each s.chips as c, i (i)}
				{@const href = chipHref(base, c)}
				{#if href}
					<a {href} class="tap inline-flex items-center rounded-full border border-border-subtle px-3 py-1 text-sm text-fg-secondary underline" data-testid="story-chip-link">{c.label}</a>
				{:else}
					<span class="rounded-full border border-border-subtle px-3 py-1 text-sm text-fg-secondary">{c.label}</span>
				{/if}
			{/each}
		</div>
	{/if}

	{#if s.compare.length}
		<section>
			<h3 class="mb-2 text-sm font-semibold text-fg-secondary">이전 {unitLabel}{scope === 'week' ? '와' : '과'} 비교</h3>
			{#if s.compare_basis}<p class="mb-2 text-xs text-fg-muted" data-testid="story-compare-basis">{s.compare_basis}</p>{/if}
			<ul class="flex flex-col gap-2">
				{#each s.compare as c (c.key)}
					<li class="flex items-center justify-between rounded bg-surface-2 p-2 text-sm">
						<span>{c.label}</span>
						<span class="text-right">
							{#if c.range}
								<a href="{base}{rangeListPath(c.range.from, c.range.to)}" class="tap inline-flex items-center justify-end font-semibold underline" aria-label="{c.label} {c.value} — 이 기간 활동 보기" data-testid="story-compare-link">{c.value}</a>
								<span class="block text-xs text-fg-muted">{deltaPctText(c.delta_pct)} <a href="{base}{rangeListPath(c.range.prev_from, c.range.prev_to)}" class="tap inline-flex items-center underline" aria-label="이전 {c.label} {c.prev} — 이전 기간 활동 보기" data-testid="story-compare-prev-link">(이전 {c.prev})</a></span>
							{:else}
								<span class="font-semibold">{c.value}</span>
								<span class="block text-xs text-fg-muted">{deltaPctText(c.delta_pct)} (이전 {c.prev})</span>
							{/if}
						</span>
					</li>
				{/each}
			</ul>
		</section>
	{/if}

	{#if s.intensity}
		<section>
			<h3 class="mb-2 text-sm font-semibold text-fg-secondary">강도 분포</h3>
			{#if s.intensity.status === 'insufficient'}
				<p class="rounded bg-surface-2 p-3 text-sm text-fg-muted">심박 존 데이터가 부족해 분포를 보여줄 수 없어요.</p>
			{:else}
				<div class="flex flex-col gap-2">
					{#each bars as [label, pct, color] (label)}
						<div class="flex items-center gap-2 text-sm">
							<span class="w-12">{label}</span>
							<div class="h-5 flex-1 rounded bg-surface-2"><div class="h-full rounded {color}" style="width: {pct}%"></div></div>
							<span class="w-10 text-right">{pct}%</span>
						</div>
					{/each}
					{#if zoneBasis}<p class="text-xs text-fg-muted" data-testid="story-zone-basis">{zoneBasis}</p>{/if}
				</div>
			{/if}
		</section>
	{/if}

	{#if s.key_sessions.length}
		<section>
			<h3 class="mb-2 text-sm font-semibold text-fg-secondary">대표 세션</h3>
			<ul class="flex flex-col gap-2">
				{#each s.key_sessions as k (k.id)}
					<li>
						<a class="block rounded bg-surface-2 p-3 text-sm" href="{base}/library/{k.id}">
							<span class="font-semibold">{k.name}</span>
							<span class="block text-fg-muted">{k.date} · {k.distance_km}km</span>
						</a>
					</li>
				{/each}
			</ul>
		</section>
	{/if}

	{#if risk}
		<p class="rounded border border-border-subtle p-3 text-sm" data-testid="story-risk">
			<span class="font-semibold">{risk.title}</span>
			{risk.body}
		</p>
	{/if}

	{#if s.milestones.length}
		<section>
			<div class="mb-2 flex items-center justify-between">
				<h3 class="text-sm font-semibold text-fg-secondary">마일스톤</h3>
				<a href="{base}/library/milestones" class="inline-flex min-h-11 items-center text-xs text-semantic-teal" data-testid="story-milestones-all">전체 보기 ›</a>
			</div>
			<ul class="flex flex-col gap-2">
				{#each s.milestones as m, i (m.id ?? i)}
					<li class="flex items-start gap-2 rounded bg-surface-2 p-3 text-sm">
						<Icon name={milestoneIconName(m.type ?? '')} class="mt-0.5 h-4 w-4 shrink-0 text-fg-muted" />
						<span class="min-w-0">
							<span class="font-semibold">{m.title ?? m.label}</span>
							<span class="block text-fg-muted">{[m.achieved_date ?? m.date, m.detail].filter(Boolean).join(' · ')}</span>
						</span>
					</li>
				{/each}
			</ul>
		</section>
	{/if}

	<button class="rounded border border-border-subtle px-3 py-2 text-sm" onclick={copyText}>
		{copied ? '복사됨' : '텍스트로 복사'}
	</button>
</div>
