// 오류/빈 분기에도 h1 이 있어야 한다(AUD-4eee31) — 소스 정적 검사.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const src = (p) => readFileSync(new URL(`../src/routes/${p}/+page.svelte`, import.meta.url), 'utf8');

test('coach 스레드 오류 분기에 보이는 h1', () => {
	assert.match(src('coach/[threadId]'), /\{#if !thread\}\s*<h1 class="[^"]*">Coach 대화<\/h1>\s*<LoadFailure/);
});
// 소스·랩 분기 h1 은 pageHeadContract.test.mjs 가 pageHeading 계약으로 검사한다.
