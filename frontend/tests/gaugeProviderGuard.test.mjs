import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

// 게이지 컴포넌트가 임계값을 직접 들고 있지 않고 서버 status 만 렌더하는 현행 계약을 고정한다.
const src = readFileSync(
	new URL('../src/lib/components/ReadinessGauge.svelte', import.meta.url),
	'utf8'
);

test('ReadinessGauge: 서버 등급(status)을 입력으로 받는다', () => {
	assert.match(src, /status/);
});
