// AUD 수동 개발분 순수 함수 — 히어로 새 상태, 게이지 출처, 플랜 기준값, 심박 근거 출처, 훈련 이야기 근거, Tanda 근거.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { heroView } from '../src/lib/todayHero.ts';
import { gaugeSourceView } from '../src/lib/gaugeSources.ts';
import { baselineAdvisory, baselineRows, baselineTitle } from '../src/lib/planBaselineView.ts';
import { hrSourceLines } from '../src/lib/predictionCompare.ts';
import { rangeListPath, parseFilters } from '../src/lib/activityFilters.ts';
import { zoneBasisText } from '../src/lib/storyPeriod.ts';
import { tandaNote } from '../src/lib/balanceView.ts';

const base = { target_date: '2026-09-29', verdict: 'as_planned', today_result: null, session: null, adjustment: null, caveats: [] };
const session = { date: '2026-10-13', title: '이지런' };

test('히어로: 플랜 시작 전·건너뜀·수동 완료는 휴식이 아니다', () => {
	const pre = heroView({ ...base, state: 'pre_plan', session });
	assert.equal(pre.headline, '플랜이 아직 시작 전이에요');
	assert.equal(pre.sub, '10월 13일 (화)부터 시작해요 · 첫 훈련 이지런');
	assert.equal(heroView({ ...base, state: 'skipped', session }).headline, '오늘은 건너뛰었어요');
	const done = heroView({ ...base, state: 'completed', session });
	assert.equal(done.headline, '오늘 완료 ✓ (수동 기록)');
	assert.deepEqual([done.tone, done.cta], ['done', 'plan']);
});

test('게이지 출처: 계산 배지·외부 입력·미상 수', () => {
	const v = gaugeSourceView({ provider: 'runpulse:formula_v1', input_sources: [
		{ key: 'sleep', label: '수면', provider: null }, { key: 'tsb', label: 'TSB', provider: 'intervals' },
		{ key: 'ctl', label: 'CTL', provider: 'runpulse:formula_v1' }] });
	assert.deepEqual(v, { kind: 'calc', valueProvider: null, providers: ['intervals'], unknown: 1 });
	assert.equal(gaugeSourceView({ provider: 'intervals' }).valueProvider, 'intervals');
	assert.equal(gaugeSourceView(null), null);
});

test('플랜 기준값: 차이·결측·배너', () => {
	const b = { as_of: '2026-09-01', source: 'goal_created', drifted: true, items: [
		{ key: 'ctl', base: 40, current: 46, delta: 6, drifted: true },
		{ key: 'vdot', base: null, current: 45, delta: null, drifted: false }] };
	assert.equal(baselineTitle(b), '9월 1일 목표 생성 시점 대비');
	assert.deepEqual(baselineRows(b).map((r) => r.text), ['40.0 → 46.0 (+6.0)', '기준값 없음 · 현재 45.0']);
	assert.match(baselineAdvisory(b, '2026-12-06').text, /CTL 차이/);
	assert.equal(baselineAdvisory({ ...b, drifted: false }, '2026-12-06'), null);
});

test('심박 근거 출처: 행마다 항상, 기기 값이 없으면 명시', () => {
	const self = { hrmax: 188, lthr: 170, lthr_source: 'hrmax_ratio' };
	const none = hrSourceLines({ self, ref: null });
	assert.equal(none.self.length, 2);
	assert.match(none.ref[0], /^출처 없음/);
	assert.deepEqual(hrSourceLines({ self, ref: { source: 'garmin', hrmax: null, lthr: 171 } }).ref,
		['HRmax · 값 없음', 'LTHR · Garmin']);
});

test('훈련 이야기: 기간 목록 링크는 목록 필터가 그대로 읽는다', () => {
	const path = rangeListPath('2026-08-01', '2026-08-31');
	const f = parseFilters(new URLSearchParams(path.split('?')[1]), '2026-09-30');
	assert.deepEqual([f.from, f.to, f.sport], ['2026-08-01', '2026-08-31', 'running']);
	assert.equal(zoneBasisText({ status: 'ok', activities: 3, zone_basis: [{ provider: 'garmin', basis: 'device_zones' }] }, () => 'Garmin'),
		'존 기준 Garmin 기기 심박 존 · 활동 3개 합산');
	assert.equal(zoneBasisText({ status: 'insufficient' }, String), '');
});

test('Tanda 근거 한 줄', () => {
	const aux = { tanda_required_km: 70, tanda_basis: 'goal', tanda_target_pace_s_km: 298.6 };
	assert.equal(tandaNote(aux), '목표 레이스 페이스 4:59/km 기준');
	assert.equal(tandaNote({ tanda_required_km: null }), null);
});

test('세션 상세 로더는 조정 조회를 직접 호출한다(검사 우회 금지)', () => {
	const src = readFileSync(new URL('../src/routes/coach/plan/[id]/session/[date]/+page.ts', import.meta.url), 'utf8');
	assert.match(src, /getTodaysAdjustment\(\)/);
});
