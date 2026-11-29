// 준비도 게이지 입력 출처 → 게이지 하단 배지 재료(AUD-7497cf). 테스트: tests/gaugeSources.test.mjs
import type { GaugeEntry, ProviderKey } from './types/index';

export interface GaugeSourceView {
	/** 게이지 값 자체의 종류 — RunPulse 계산이면 'calc', 외부 서비스 값이면 null(provider 배지로). */
	kind: 'calc' | null;
	/** kind 가 null 일 때 값의 provider. */
	valueProvider: ProviderKey | null;
	/** 입력 중 RunPulse 계산이 아닌 서비스(중복 제거). */
	providers: ProviderKey[];
	/** 출처를 모르는 입력 수. */
	unknown: number;
}

const isRunpulse = (p: ProviderKey | null | undefined) => !!p && p.startsWith('runpulse');

export function gaugeSourceView(entry: GaugeEntry | null | undefined): GaugeSourceView | null {
	if (!entry) return null;
	const inputs = entry.input_sources ?? [];
	const providers = inputs.map((i) => i.provider).filter((p): p is ProviderKey => !!p && !isRunpulse(p));
	return {
		kind: isRunpulse(entry.provider) ? 'calc' : null,
		valueProvider: isRunpulse(entry.provider) ? null : entry.provider,
		providers: [...new Set(providers)],
		unknown: inputs.filter((i) => !i.provider).length
	};
}
