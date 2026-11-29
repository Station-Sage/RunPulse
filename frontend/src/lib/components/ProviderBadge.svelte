<script lang="ts">
	// 값의 출처 서비스 배지(AUD-10007c) — provider 를 모르면 추정하지 않고 '출처 미상'.
	import { providerBadgeClass, providerLabel, providerLabelCompact } from '$lib/provider';
	import type { ProviderKey } from '$lib/types';

	let { provider }: { provider: ProviderKey | null | undefined } = $props();
</script>

<span
	class="inline-flex items-center rounded px-1.5 py-0.5 text-[10px] {provider ? providerBadgeClass(provider) : 'border border-fg-muted/40 text-fg-muted'}"
	title={provider ? providerLabel(provider) : '어느 서비스에서 온 값인지 기록이 없어요'}
	data-testid="provider-badge">{provider ? providerLabelCompact(provider) : '출처 미상'}</span
>
