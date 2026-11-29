<script lang="ts">
	// 체력·피로·폼 차트 범례 — 라벨을 누르면 메트릭 드릴(근거 패널)이 열리고, 계산식·출처를 함께 보여준다.
	import { openDrill } from '$lib/drillStack';
	import { FORM_CHART_SERIES, seriesSummary } from '$lib/chartSeries';
</script>

<ul class="flex flex-col gap-0.5 text-[11px]" aria-label="차트 범례" data-testid="chart-series-legend">
	{#each FORM_CHART_SERIES as s (s.slug)}
		<li class="flex flex-wrap items-center gap-x-2">
			<button
				type="button"
				onclick={() => openDrill(s.slug)}
				class="inline-flex min-h-11 items-center gap-1 text-fg-secondary underline decoration-dotted hover:text-fg-primary"
				aria-label="{s.label} 근거 보기"
				data-testid="legend-{s.slug}"
			>
				<span style="color:{s.color}" aria-hidden="true">●</span>{s.label}
			</button>
			<span class="text-fg-muted">{seriesSummary(s)}</span>
		</li>
	{/each}
</ul>
