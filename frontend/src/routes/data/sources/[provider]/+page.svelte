<script lang="ts">
	import PageHead from '$lib/components/ui/PageHead.svelte';
	import { say } from '$lib/a11y/say';
	import { pageHeading } from '$lib/a11y/pageHeading';
	import type { DataSourcePageData } from './+page';
	import { base } from '$app/paths';
	import { page } from '$app/state';
	import { backTarget } from '$lib/backNav';
	import { invalidateAll } from '$app/navigation';
	import StatTile from '$lib/components/data/StatTile.svelte';
	import ConnectPanel from '$lib/components/data/ConnectPanel.svelte';
	import SyncRunRow from '$lib/components/data/SyncRunRow.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import { sourceLine, syncProviderName } from '$lib/syncState';
	import { patchSourceEnabled } from '$lib/api/data';
	import { kick, runTrigger, syncStore } from '$lib/syncStore.svelte';

	let { data }: { data: DataSourcePageData } = $props();
	const d = $derived(data.detail);
	const line = $derived(d ? sourceLine(d) : null);
	let enabledNow = $state<boolean | null>(null);
	let undoVisible = $state(false);
	let toggleError = $state<string | null>(null);
	let undoTimer: ReturnType<typeof setTimeout> | undefined;
	const enabled = $derived(enabledNow ?? d?.enabled ?? false);

	async function setEnabled(next: boolean, fromUndo = false) {
		if (!d) return;
		toggleError = null;
		clearTimeout(undoTimer);
		try {
			await patchSourceEnabled(d.provider, next);
			enabledNow = next;
			undoVisible = !next && !fromUndo;
			if (undoVisible) undoTimer = setTimeout(() => (undoVisible = false), 5000);
			await Promise.all([kick(), invalidateAll()]);
			enabledNow = null;
		} catch {
			toggleError = '변경하지 못했어요. 잠시 후 다시 시도해 주세요';
		}
	}

	const maxCount = $derived(d ? Math.max(1, ...d.coverage.months.map((m) => m.count)) : 1);
</script>

<PageHead title={`${syncProviderName(data.provider)}`} heading={pageHeading(data.notFound || !d || !line ? 'failed' : 'ok', syncProviderName(data.provider), ['ok'])} />

<div class="flex flex-col gap-5 px-4 py-4">
	<a href="{base}{backTarget('/data/sources/x', page.url.searchParams.get('from'), base, '/data/sources')}" class="tap-min text-xs text-fg-muted hover:text-fg-secondary" data-testid="source-back">‹ {page.url.searchParams.get('from') ? '이전' : '소스'}</a>

	{#if data.notFound}
		<EmptyState title="알 수 없는 소스예요" actionLabel="소스 목록" actionHref="{base}/data/sources" />
	{:else if !d || !line}
		<ErrorState message="소스를 불러오지 못했어요" onRetry={() => invalidateAll()} />
	{:else}
		<header>
			<h1 class="text-lg font-semibold text-fg-primary">{syncProviderName(d.provider)}</h1>
			<p class="break-words text-sm text-fg-secondary"><span aria-hidden="true">{line.glyph}</span> {line.text}</p>
			{#if d.last_error && d.last_error.message_ko !== line.text}<p class="mt-1 break-words text-xs text-semantic-red">{d.last_error.message_ko}</p>{/if}
		</header>

		{#if d.connection === 'connected'}
			<button
				type="button"
				class="min-h-11 rounded-lg bg-fg-primary px-4 py-2.5 text-sm font-medium text-surface-1 disabled:opacity-50"
				disabled={!d.enabled || !!d.running || syncStore.triggering}
				onclick={() => runTrigger([d.provider])}
			>
				{d.running ? '동기화 중…' : '이 소스 동기화'}
			</button>
		{/if}

		{#if d.connection === 'connected'}
			<section aria-label="동기화 포함" class="flex items-center justify-between rounded-lg border border-border-subtle bg-surface-2 p-3">
				<span class="text-sm text-fg-primary">동기화에 포함</span>
				<label class="flex items-center gap-2 text-xs text-fg-secondary">
					<input type="checkbox" checked={enabled} onchange={(e) => setEnabled(e.currentTarget.checked)} />
					{enabled ? '켜짐' : '꺼짐'}
				</label>
			</section>
			<p class="text-xs text-fg-secondary">
				{enabled
					? '끄면 자동·수동 동기화에서 빠지고, 진행 중인 동기화는 중단돼요. 과거 기록은 그대로 보존돼요.'
					: '꺼진 동안은 새 데이터를 가져오지 않아요. 과거 기록은 그대로 보존돼요.'}
			</p>
			{#if undoVisible}
				<p class="text-xs text-fg-secondary" use:say={{ text: '동기화에서 제외했어요' }}>
					동기화에서 제외했어요 <button type="button" class="underline" onclick={() => setEnabled(true, true)}>되돌리기</button>
				</p>
			{/if}
			{#if toggleError}<p class="text-xs text-semantic-red" use:say={{ text: toggleError, level: 'assertive' }}>{toggleError}</p>{/if}
		{/if}

		<ConnectPanel provider={d.provider} connected={d.connection === 'connected'} activityCount={d.counts.activities} accountEmail={d.account_email ?? ''} />

		<section aria-label="보유 데이터" class="grid grid-cols-2 gap-2">
			<StatTile label="활동" value={d.counts.activities.toLocaleString()} />
			<StatTile label="웰니스" value={d.counts.wellness_days.toLocaleString()} sub="일" />
			<StatTile label="스트림" value={d.counts.streams.toLocaleString()} />
			<StatTile label="랩" value={d.counts.laps.toLocaleString()} />
		</section>

		<section aria-label="12개월 커버리지">
			<h2 class="mb-2 text-sm font-semibold text-fg-primary">최근 12개월</h2>
			{#if d.coverage.months.length === 0}
				<p class="text-sm text-fg-muted">이 기간의 활동이 없어요</p>
			{:else}
				<ul class="flex flex-col gap-1">
					{#each d.coverage.months as m (m.month)}
						<li class="flex items-center gap-2 text-xs">
							<span class="w-14 shrink-0 text-fg-muted tabular-nums">{m.month}</span>
							<span class="h-2 rounded bg-semantic-teal" style="width:{(m.count / maxCount) * 100}%"></span>
							<span class="text-fg-secondary tabular-nums">{m.count}</span>
						</li>
					{/each}
				</ul>
			{/if}
		</section>

		<section aria-label="최근 동기화">
			<h2 class="mb-1 text-sm font-semibold text-fg-primary">최근 동기화</h2>
			{#if d.recent_runs.length === 0}
				<p class="py-2 text-sm text-fg-muted">아직 기록이 없어요</p>
			{:else}
				<ul>{#each d.recent_runs as run (run.id)}<SyncRunRow {run} showProvider={false} />{/each}</ul>
			{/if}
		</section>
	{/if}
</div>
