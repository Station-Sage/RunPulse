<script lang="ts">
	// 오늘 '다음 세션' 카드의 CTL — 값만 던지지 않고 라이브러리 상세로 잇고 기준일을 덧붙인다.
	import { base } from '$app/paths';
	import { ctlEvidence } from '$lib/planDetailView';

	let { ctl, asOf = null, today }: { ctl: number | null | undefined; asOf?: string | null; today: string } = $props();
	const ev = $derived(ctlEvidence(base, ctl, asOf, today));
</script>

{#if ev}
	<span data-testid="ctl-evidence"> · <a href={ev.href} class="tap-min underline decoration-dotted hover:text-fg-primary">CTL {ev.text}</a>{#if ev.asOfText} <span class="text-[11px]">({ev.asOfText})</span>{/if}</span>
{/if}
