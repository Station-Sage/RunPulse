import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

// 입력별 출처(gaugeSources.ts)는 DECISIONS.md [AUD-7497cf] 결정 대기 — 현행 GaugeEntry 계약만 고정한다.
const types = readFileSync(new URL('../src/lib/types/index.ts', import.meta.url), 'utf8');

test('GaugeEntry: 계산 출처 provider 필드를 싣는다', () => {
	const body = types.match(/export interface GaugeEntry \{([\s\S]*?)\n\}/);
	assert.ok(body);
	assert.match(body[1], /provider: ProviderKey \| null;/);
});
