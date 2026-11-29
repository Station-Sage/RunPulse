<script lang="ts">
	// §C6 출처 종류 배지 — calc(RunPulse 계산)·user_input(직접 입력)·device(기기 측정) 중립 배지(AUD-0734c9).
	// 어느 서비스인지는 ProviderBadge 가 맡는다. 계산 버전·시각(detail)은 API 가 내려줄 때만.
	let {
		kind,
		detail
	}: {
		kind: 'calc' | 'user_input' | 'device';
		/** 예: 'pmc_v2 · 06:10 계산' */
		detail?: string;
	} = $props();

	const LABELS = { calc: 'RunPulse 계산', user_input: '직접 입력', device: '기기 측정' } as const;
	const label = $derived(LABELS[kind]);
</script>

<span
	class="inline-flex items-center rounded border border-fg-muted/40 px-1.5 py-0.5 text-[10px] text-fg-secondary"
	title={detail}
	data-testid="source-badge"
>
	{label}
</span>
