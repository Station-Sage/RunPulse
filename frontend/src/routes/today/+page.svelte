<script lang="ts">
	import InsightBanner from '$lib/components/InsightBanner.svelte';
	import PageHead from '$lib/components/ui/PageHead.svelte';
	import { say } from '$lib/a11y/say';
	import { pageHeading } from '$lib/a11y/pageHeading';
	// 10-today design §2 — B1 히어로 → B2 체크인 → B3 게이지 → B4 다음 세션 → B6 최근 활동 → B7 차트/내러티브.
	import type { TodayPageData } from './+page';
	import { toQuickInputExisting } from '$lib/checkinView';
	import { goto, invalidate } from '$app/navigation';
	import ReadinessGauge from '$lib/components/ReadinessGauge.svelte';
	import TodayHero from '$lib/components/TodayHero.svelte';
	import TodayRecent from '$lib/components/TodayRecent.svelte';
	import TodayNarrative from '$lib/components/TodayNarrative.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';
	import { failureCause } from '$lib/loadFailure';
	import MetricBreakdown from '$lib/components/MetricBreakdown.svelte';
	import DrillPanel from '$lib/components/DrillPanel.svelte';
	import MilestonesPanel from '$lib/components/MilestonesPanel.svelte';
	import TodayNextSession from '$lib/components/TodayNextSession.svelte';
	import TodayFormChart from '$lib/components/TodayFormChart.svelte';
	import UnlockList from '$lib/components/today/UnlockList.svelte';
	import ColdStartProgress from '$lib/components/today/ColdStartProgress.svelte';
	import TodayShoeAlert from '$lib/components/today/TodayShoeAlert.svelte';
	import { isSmallData, lockedRows } from '$lib/unlock';
	import TodayEmpty from '$lib/components/TodayEmpty.svelte';
	import { redirectToWelcomeIfNew } from '$lib/welcomeRedirect';
	import { onMount } from 'svelte';
	import QuickInput from '$lib/components/QuickInput.svelte';
	import ContextChips from '$lib/components/ContextChips.svelte';
	import { staleBanner } from '$lib/contextView';
	import RaceSummaryLine from '$lib/components/RaceSummaryLine.svelte';
	import { EXPLAIN_SUPPORTED_SLUGS } from '$lib/api/metrics';
	import { openDrill } from '$lib/drillStack';
	import { swrEvict } from '$lib/loadCache';
	import { loadCoverageNotice } from '$lib/healthNotice';
	import { demoActive } from '$lib/demoMode';
	import { postCheckin } from '$lib/api/today';
	import { checkinUndoPayload } from '$lib/checkinView';
	import Toast from '$lib/components/Toast.svelte';
	import { morningAsOf } from '$lib/todayHero';
	import { base } from '$app/paths';
	import MetricTerm from '$lib/components/MetricTerm.svelte';
	import { termInfo } from '$lib/metricTerms';
	import type { DrillTarget } from '$lib/evidence';
	import type { CheckinPayload, CheckinRow } from '$lib/types';

	let { data }: { data: TodayPageData } = $props();

	let checkin = $state(data.today?.checkin ?? null);
	let savingCheckin = $state(false);
	let checkinError = $state<string | null>(null);
	// T-19: 저장 확인 + 되돌리기(직전 기록으로 복원).
	let checkinToast = $state(false);
	let checkinBefore: CheckinRow | null = null;

	// 임의 슬러그·scope 드릴(EvidenceQuote 칩)은 기존 MetricBreakdown 스택, 게이지 3종은 DrillPanel(URL 스택).
	let drillStack = $state<DrillTarget[]>([]);
	let showMilestonesPanel = $state(false);

	const todayDate = $derived(data.today?.status.date ?? '');
	const drillTop = $derived(drillStack.length > 0 ? drillStack[drillStack.length - 1] : null);

	function handleDrillInput(slug: string) {
		const top = drillTop;
		drillStack = [...drillStack, { slug, scopeType: top?.scopeType ?? 'daily', scopeId: top?.scopeId ?? todayDate }];
	}

	function openEvidence(t: DrillTarget) {
		if (t.scopeType === 'daily' && EXPLAIN_SUPPORTED_SLUGS.has(t.slug)) {
			openDrill(t.slug, t.scopeId);
			return;
		}
		drillStack = [...drillStack, t];
	}

	function openMonth() {
		const d = new Date();
		void goto(`${base}/library/story/${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`);
	}

	const retry = () => { swrEvict('app:today'); return invalidate('app:today'); };

	async function handleSaveCheckin(value: CheckinPayload, undo = false) {
		savingCheckin = true;
		checkinError = null;
		const before = checkin;
		try {
			checkin = await postCheckin(value);
			checkinBefore = before;
			checkinToast = !undo;
			// 피로 입력은 히어로 판정에 반영된다 — 캐시를 비우고 다시 불러온다(design §3 B2 "저장 후 invalidate").
			swrEvict('app:today');
			void invalidate('app:today');
		} catch (e) {
			checkinError = e instanceof Error ? e.message : '저장에 실패했습니다.';
		} finally {
			savingCheckin = false;
		}
	}
	onMount(() => {
		if (data.today && data.today.recent_activities.length === 0) void redirectToWelcomeIfNew();
	});
</script>

<!-- ok 만 자식(TodayHero 등)이 h1 을 그린다. empty(EmptyState 는 h1 없음)·failed 는 PageHead 가 보이는 h1 소유. -->
<PageHead title="Today" heading={pageHeading(data.today ? 'ok' : data.errorKind === 'failed' ? 'failed' : 'empty', 'Today', ['ok'])} />

{#if !data.today}
	{#if data.errorKind === 'failed'}
		<div class="px-4 py-10">
			<ErrorState
				message={`오늘 권고를 불러오지 못했어요. ${failureCause(data.failure?.kind ?? 'server')}`}
				failure={data.failure ?? undefined}
				detail={data.errorMessage ?? undefined}
				onRetry={() => invalidate('app:today')}
			/>
		</div>
	{:else}
		<TodayEmpty />
	{/if}
{:else}
	{@const status = data.today.status}
	{@const briefing = data.today.briefing}
	{@const readiness = data.today.readiness}
	{@const unlock = data.today.unlock}
	{@const stale = staleBanner({ episodes: data.today.context?.active ?? [], illness_reconfirm: data.today.context?.illness_reconfirm ?? null, consent: { action: null, needs_first_prompt: false }, health_question: false })}
	{@const locked = new Set(lockedRows(unlock).map((r) => r.key))}

<DrillPanel scopeType="daily" scopeId={todayDate} fromTag="today">
	<div class="flex flex-col gap-6 px-4 py-4 lg:grid lg:grid-cols-2 lg:items-start lg:gap-x-8">
		<section class="flex flex-col gap-3 lg:col-start-1 lg:row-start-1">
			<InsightBanner />
			{#if !$demoActive && loadCoverageNotice(data.today.data_health)}
				<p class="rounded-lg border border-semantic-amber/40 bg-semantic-amber/10 px-3 py-2 text-xs text-fg-secondary" role="note">{loadCoverageNotice(data.today.data_health)}</p>
			{/if}
			{#if isSmallData(unlock) && data.today.recent_activities.length > 0 && !briefing.state}
				<ColdStartProgress activities={data.today.recent_activities} />
			{:else}
				{#await Promise.all([data.raceHub, data.nextSession.then((n) => n.adjustment).catch(() => null)])}
					<TodayHero {briefing} goal={null} {readiness} onEvidence={openEvidence} onRetry={retry} />
				{:then [hub, adjustment]}
					<TodayHero {briefing} goal={hub?.goal ?? null} {adjustment} {readiness} onEvidence={openEvidence} onRetry={retry} />
				{/await}
			{/if}
			<RaceSummaryLine summary={data.today.race_summary} onRetry={() => invalidate('app:today')} />
			{#if stale}<p class="rounded-lg bg-semantic-amber/10 px-3 py-2 text-sm text-fg-primary" use:say={{ text: stale }}>{stale}</p>{/if}
			<ContextChips onChange={() => { swrEvict('app:today'); void invalidate('app:today'); }} />
			<QuickInput
				compact={true}
				existing={toQuickInputExisting(checkin)}
				saving={savingCheckin}
				dismissDate={todayDate}
				onSave={handleSaveCheckin}
			/>
			{#if checkinError}<p class="text-xs text-semantic-red">{checkinError}</p>{/if}
			<Toast open={checkinToast} message="오늘 컨디션을 저장했어요" onUndo={() => void handleSaveCheckin(checkinUndoPayload(checkinBefore), true)} onDismiss={() => (checkinToast = false)} />
		</section>

		<div class="flex flex-col gap-3 border-t border-border-subtle pt-3 lg:col-start-1 lg:row-start-2">
			<TodayNextSession nextSession={data.nextSession} raceHub={data.raceHub} week={data.today.week_compliance} today={status.date} onRetry={retry} />
		</div>

		<section class="flex flex-col gap-3 lg:col-start-2 lg:row-start-1">
			<h2 class="sr-only">컨디션</h2>
			<div class="flex items-center justify-between text-[11px] text-fg-muted">
				<span>{morningAsOf(data.today.as_of?.date ?? status.date)}</span>
				<span class="rounded bg-surface-3 px-1.5 py-0.5">RunPulse 계산</span>
			</div>
			{#if locked.size < 3}
				<div class="grid gap-2" style="grid-template-columns: repeat({3 - locked.size}, minmax(0, 1fr))">
					{#if !locked.has('utrs')}<ReadinessGauge slug="utrs" label="UTRS" kind="ring" entry={readiness?.utrs ?? null} />{/if}
					{#if !locked.has('cirs')}<ReadinessGauge slug="cirs" label="CIRS" kind="track" entry={readiness?.cirs ?? null} />{/if}
					{#if !locked.has('tsb')}<ReadinessGauge slug="tsb" label="TSB" kind="bipolar" entry={readiness?.tsb ?? null} />{/if}
				</div>
			{/if}
			<p class="flex flex-wrap items-center gap-x-3 text-[11px] text-fg-muted" data-testid="gauge-terms">
				{#each ['utrs', 'cirs', 'tsb'] as const as k (k)}
					{#if !locked.has(k)}<span>{termInfo(k)?.label}<MetricTerm slug={k} label={termInfo(k)?.label ?? k} /></span>{/if}
				{/each}
			</p>
			<UnlockList {unlock} />
			<TodayRecent activities={data.today.recent_activities} />
		</section>

		<section class="flex flex-col gap-3 border-t border-border-subtle pt-4 lg:col-start-2 lg:row-start-2">
			<h2 class="text-xs uppercase tracking-wide text-fg-muted">흐름 · 훈련 · 성장</h2>
			<TodayFormChart chart={data.formChart} raceHub={data.raceHub} onMonth={openMonth} onRetry={retry} onEvidence={openEvidence} />
			<TodayNarrative
				narrative={data.narrative}
				ctl={status.training_status.ctl ?? null}
				onEvidence={openEvidence}
				onMonth={openMonth}
				onMilestones={() => { showMilestonesPanel = true; }}
			/>
		</section>

		<section class="flex flex-col gap-2 border-t border-border-subtle pt-4 lg:col-span-2">
			<h2 class="text-xs uppercase tracking-wide text-fg-muted">원본 데이터</h2>
			{#if !$demoActive}<TodayShoeAlert />{/if}
			<a href="{base}/library" class="inline-flex min-h-11 items-center text-sm text-fg-secondary hover:text-fg-primary">Library에서 전체 탐색 →</a>
		</section>
	</div>

	{#if drillTop}
		<MetricBreakdown slug={drillTop.slug} scopeType={drillTop.scopeType} scopeId={drillTop.scopeId} onClose={() => { drillStack = []; }} onDrillInput={handleDrillInput} />
	{/if}
	{#if showMilestonesPanel}<MilestonesPanel onClose={() => { showMilestonesPanel = false; }} />{/if}
</DrillPanel>
{/if}
