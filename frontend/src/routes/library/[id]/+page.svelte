<script lang="ts">
	import PageHead from '$lib/components/ui/PageHead.svelte';
	import { pageHeading } from '$lib/a11y/pageHeading';
	// 03c-library.md 3-C — 활동 상세 요약 탭. 나머지 탭은 별도 라우트(ActivityTabs).
	import type { ActivityPageData } from './+page';
	import RouteMap from '$lib/components/RouteMap.svelte';
	import MetricCell from '$lib/components/MetricCell.svelte';
	import DrillPanel from '$lib/components/DrillPanel.svelte';
	import { openDrill } from '$lib/drillStack';
	import { providerLabel } from '$lib/provider';
	import { formatDuration, formatElevation, formatPace } from '$lib/format';
	import { altCells, hrCell, paceCell, showDistance, timeCell, type HeroCell } from '$lib/activityDisplay';
	import { emptyDataNote, envItems, feedbackSummary } from '$lib/activityDetailView';
	import Toast from '$lib/components/Toast.svelte';
	import { putActivityFeedback } from '$lib/api/activityFeedback';
	import { formatMetricValue, metricUnit, pickKeyMetrics } from '$lib/metrics';
	import { base } from '$app/paths';
	import type { ProviderKey } from '$lib/types';
	import ActivityMoreMenu from '$lib/components/ActivityMoreMenu.svelte';
	import ActivityFeedbackSheet from '$lib/components/ActivityFeedbackSheet.svelte';
	import ActivityShoeChip from '$lib/components/ActivityShoeChip.svelte';
	import type { ActivityFeedback } from '$lib/types';
	import ActivityVerdict from '$lib/components/ActivityVerdict.svelte';
	import SplitBars from '$lib/components/SplitBars.svelte';
	import ActivityTimeline from '$lib/components/ActivityTimeline.svelte';
	import { impactView } from '$lib/activityImpact';
	import AiMark from '$lib/components/AiMark.svelte';
	import { page } from '$app/state';
	import { replaceState } from '$app/navigation';
	import { parseSeg } from '$lib/activityUrlState';
	import { createActivitySelection } from '$lib/stores/activitySelection';

	let { data }: { data: ActivityPageData } = $props();

	const core = $derived(data.activity?.core ?? null);
	const display = $derived(data.activity?.display ?? null);
	const heroCells = $derived.by((): HeroCell[] => {
		if (!core) return [];
		const t = timeCell(display, core.duration_sec ?? null);
		const hr = hrCell(core.avg_hr);
		if (!display) {
			const p = core.avg_pace_sec_km != null ? formatPace(core.avg_pace_sec_km).replace('/km', '') : '—';
			return [t, { label: '평균 페이스', value: p, unit: p === '—' ? '' : '/km' }, hr];
		}
		const p = paceCell(display);
		if (p) return [t, p, hr];
		const alts = altCells(display).filter((c) => c.label !== '시간');
		return [t, ...alts].slice(0, 3);
	});
	const metricsByCategory = $derived(data.activity?.metrics_by_category ?? {});
	const splits = $derived(data.activity?.splits ?? []);
	const series = $derived(data.activity?.series ?? null);
	const envList = $derived(envItems(data.activity?.environment));
	const streamNote = $derived(emptyDataNote('streams', data.activity));
	const zones = $derived(data.activity?.hr_zones ?? null);
	const sourceDiffs = $derived((data.activity?.source_diffs ?? []).filter((d) => d.significant));
	const keyMetrics = $derived(pickKeyMetrics(metricsByCategory));
	const impact = $derived(impactView(data.activity?.impact));

	let feedback = $state<ActivityFeedback | null>(data.activity?.feedback ?? null);
	let sheetOpen = $state(false);
	$effect(() => { feedback = data.activity?.feedback ?? null; });
	// 시트에서 전부 비워 저장하면 서버가 삭제한다 — 되돌리기 토스트로 직전 값을 복원(A-26).
	let removed = $state<ActivityFeedback | null>(null);
	function onFeedbackSaved(fb: ActivityFeedback | null) {
		removed = fb == null && feedback != null ? feedback : null;
		feedback = fb;
	}
	async function undoRemove() {
		const prev = removed;
		removed = null;
		if (!prev || !core) return;
		try {
			feedback = await putActivityFeedback(core.id, { rpe: prev.rpe, pain: prev.pain, pain_sites: prev.pain_sites, note: prev.note });
		} catch {
			/* 되돌리기 실패는 시트에서 다시 입력 가능 — 조용히 둔다 */
		}
	}

	const selection = createActivitySelection();
	// 지도·스플릿 구간·경로 색 선택은 새로고침·공유 후에도 복원된다(`?seg=`·`?map=hr`, replaceState).
	const initialSeg = parseSeg(page.url.searchParams.get('seg'));
	if (initialSeg != null) selection.update((s) => ({ ...s, seg: initialSeg }));
	const initialMap = page.url.searchParams.get('map') === 'hr' ? 'hr' : 'pace';
	function syncUrl(key: string, value: string | null) {
		const u = new URL(page.url);
		if (value) u.searchParams.set(key, value);
		else u.searchParams.delete(key);
		replaceState(u, page.state);
	}
	function selectSeg(seg: number | null) {
		selection.update((s) => ({ ...s, seg }));
		syncUrl('seg', seg == null ? null : String(seg));
	}
	const zoneTotal = $derived(zones ? zones.sec.reduce((a, b) => a + b, 0) : 0);
	const ZONE_OPACITY = ['opacity-30', 'opacity-45', 'opacity-60', 'opacity-80', 'opacity-100'];

	function openMetric(slug: string) {
		openDrill(slug);
	}
</script>

<!-- ok 만 레이아웃 헤더가 h1(활동명)을 그린다. 활동을 못 찾은 분기는 PageHead 가 보이는 h1 소유. -->
<PageHead title={`${core?.name ?? '활동 상세'}`} heading={pageHeading(core ? 'ok' : 'failed', '활동 상세', ['ok'])} />

<DrillPanel scopeType="activity" scopeId={String(core?.id ?? '')}>

{#if !core}
	<div class="flex flex-col items-center gap-3 px-4 py-20 text-center">
		<p class="text-lg text-fg-secondary">활동을 찾을 수 없습니다</p>
		{#if data.errorMessage}
			<p class="text-xs text-fg-muted">{data.errorMessage}</p>
		{/if}
		<a href="{base}/library/activities" class="tap-min text-sm text-fg-secondary underline">‹ 목록으로</a>
	</div>
{:else}
	<!-- 요약 탭 본문 -->
	<div class="flex flex-col gap-5 px-4 py-4">

		<!-- 히어로 통계 -->
		<section class="flex flex-col gap-3" aria-label="활동 요약">
			{#if core.distance_m != null && showDistance(display)}
				<div class="flex items-end gap-2">
					<span class="font-mono text-5xl font-bold leading-none">{display?.pace?.unit === '/100m' ? Math.round(core.distance_m) : (core.distance_m / 1000).toFixed(2)}</span>
					<span class="pb-1 text-lg text-fg-muted">{display?.pace?.unit === '/100m' ? 'm' : 'km'}</span>
				</div>
			{/if}
			<div class="grid grid-cols-3 gap-3 rounded-lg border border-border-subtle bg-surface-2 px-4 py-3">
				{#each heroCells as c (c.label)}
					<div class="flex flex-col gap-0.5">
						<span class="text-[11px] text-fg-muted">{c.label}</span>
						<span class="font-mono text-xl font-bold">{c.value}{#if c.unit}<span class="text-xs font-normal text-fg-muted {c.unit.startsWith('/ 총') ? 'block' : ''}"> {c.unit}</span>{/if}</span>
					</div>
				{/each}
			</div>
			{#if core.elevation_gain != null && (core.elevation_gain as number) > 0}
				{@const elev = formatElevation(core.elevation_gain as number)}
				<p class="text-xs text-fg-muted">누적 상승 <span class="font-mono font-bold text-fg-secondary">{elev.display}</span> {elev.unit}</p>
			{/if}
		</section>

		{#key core.id}<ActivityShoeChip activityId={core.id} shoe={data.activity?.shoe} />{/key}

		<ActivityVerdict verdict={data.activity?.verdict} onDrill={openMetric} />

		<div class="grid grid-cols-1 gap-4 md:grid-cols-2">
			{#if series}
				<RouteMap {series} selectedSeg={$selection.seg} cursorDist={$selection.cursorDist} onSelect={selectSeg} initialMode={initialMap} onModeChange={(m) => syncUrl('map', m === 'hr' ? 'hr' : null)} />
			{/if}
			{#if splits.length > 0}
				<SplitBars {splits} selectedSeg={$selection.seg} onSelect={selectSeg} />
			{/if}
		</div>

		{#if series}
			<ActivityTimeline {series} elevGainM={(core.elevation_gain as number | null) ?? null} onCursor={(d) => selection.update((s) => ({ ...s, cursorDist: d }))} />
		{:else}
			<p class="text-xs text-fg-muted" data-testid="summary-no-stream">스트림 데이터 없음 · {streamNote.reason}{#if streamNote.action}{' '}<a href="{base}{streamNote.action.path}" class="inline-flex min-h-11 items-center underline">{streamNote.action.label}</a>{/if}</p>
		{/if}

		{#if envList.length > 0}
			<section class="flex flex-wrap gap-x-4 gap-y-1 rounded-lg border border-border-subtle bg-surface-2 px-3 py-2 text-sm" data-testid="env-line" aria-label="환경">
				<span class="text-xs uppercase tracking-wide text-fg-muted">환경</span>
				{#each envList as it (it.label)}<span>{it.label} <span class="font-mono">{it.value}</span></span>{/each}
			</section>
		{/if}

		<!-- 이 러닝의 의미 -->
		{#if impact.lines.length > 0}<section class="flex flex-col gap-1 rounded-lg border border-border-subtle bg-surface-2 p-3" data-testid="activity-impact"><h2 class="text-xs uppercase tracking-wide text-fg-muted">이 러닝의 의미{#if impact.ai}<span class="ml-1"><AiMark source="ai" prefix /></span>{/if}</h2>{#if impact.ai}<p class="text-sm leading-relaxed text-fg-primary" data-testid="impact-ai">{impact.ai}</p>{/if}{#each impact.lines as line}<p class="text-sm {impact.ai ? 'text-fg-secondary' : 'text-fg-primary'}">{line}</p>{/each}</section>{/if}

		<!-- 핵심 메트릭 그리드 (최대 8개) -->
		{#if keyMetrics.length > 0}
			<section class="flex flex-col gap-2">
				<div class="flex items-center justify-between"><h2 class="text-xs uppercase tracking-wide text-fg-muted">핵심 메트릭</h2><a href="{base}/library/{core.id}/metrics" class="inline-flex min-h-11 items-center text-xs text-fg-secondary hover:text-fg-primary">전체 메트릭 보기 →</a></div>
				<div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
					{#each keyMetrics as m (m.metric_name)}
						<MetricCell
							slug={m.metric_name}
							label={m.description || m.metric_name}
							value={formatMetricValue(m)}
							unit={metricUnit(m) || undefined}
							provider={(m.provider as ProviderKey) ?? null}
							drillable={true}
							onDrill={(p) => openMetric(p.slug)}
							unavailable={m.numeric_value == null}
							status={m.status}
							note={m.status_label}
						/>
					{/each}
				</div>
			</section>
		{/if}

		{#if zones && zoneTotal > 0}
			<section class="flex flex-col gap-2" data-testid="hr-zones">
				<div class="flex items-center justify-between">
					<h2 class="text-xs uppercase tracking-wide text-fg-muted">HR 존 분포</h2>
					<span class="text-xs text-fg-muted">{providerLabel(zones.provider as ProviderKey)} · {zones.basis === 'intervals_zones' ? '개인 존' : '기기 존'}</span>
				</div>
				<div class="flex flex-col gap-1.5">
					{#each zones.sec as sec, i (i)}
						{@const pct = Math.round((sec / zoneTotal) * 100)}
						<div class="flex items-center gap-2 text-xs">
							<span class="w-5 font-mono text-fg-secondary">Z{i + 1}</span>
							<div class="h-2 flex-1 rounded bg-surface-3">
								<div class="h-2 rounded bg-series-1 {ZONE_OPACITY[i] ?? 'opacity-100'}" style="width:{pct}%"></div>
							</div>
							<span class="w-24 text-right font-mono text-fg-secondary">{pct}% · {formatDuration(sec)}</span>
						</div>
					{/each}
				</div>
			</section>
		{/if}

		{#if sheetOpen}
			<ActivityFeedbackSheet activityId={core.id} existing={feedback} onSaved={onFeedbackSaved} onClose={() => (sheetOpen = false)} />
		{:else if feedback}
			<button type="button" onclick={() => (sheetOpen = true)} data-testid="feedback-summary"
				class="self-start min-h-11 max-w-full truncate rounded-lg border border-border-subtle bg-surface-2 px-3 py-2 text-left text-sm text-fg-secondary hover:bg-surface-3">
				{feedbackSummary(feedback)}
			</button>
		{/if}

		<div class="flex flex-wrap items-center gap-3 text-xs">
			<ActivityMoreMenu activityId={core.id} menu={data.activity?.menu} onFeedback={() => (sheetOpen = true)} />
			{#if sourceDiffs.length > 0}
				<a href="{base}/library/{core.id}/providers" class="inline-flex min-h-11 items-center rounded-full border border-border-subtle px-3 text-fg-secondary hover:text-fg-primary" data-testid="source-diff-chip">소스 차이 {sourceDiffs.length}건</a>
			{/if}
			<a href="{base}/coach/new?activity={core.id}" class="hidden rounded-full border border-border-subtle px-3 py-1 text-fg-secondary hover:text-fg-primary md:inline" data-testid="ask-coach">코치에게 묻기</a>
		</div>

		<div class="h-20 md:hidden" aria-hidden="true"></div>
	</div>
{/if}
<Toast open={removed !== null} message="피드백을 지웠어요" onUndo={() => void undoRemove()} onDismiss={() => (removed = null)} />
{#if core}
	<a href="{base}/coach/new?activity={core.id}" class="fixed inset-x-4 bottom-[4.5rem] z-20 flex h-14 items-center justify-center rounded-xl bg-fg-primary text-sm font-medium text-surface-1 shadow-lg md:hidden" data-testid="ask-coach-cta">코치에게 묻기</a>
{/if}
</DrillPanel>
