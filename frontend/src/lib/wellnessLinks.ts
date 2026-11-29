/** 웰니스 추세 카드 링크·밴드 문구 헬퍼 — 메트릭 상세 링크와 '평소 p25–p75' 산출 근거 표기. */

/** 메트릭 상세 링크. date 가 있으면 해당 날짜 기준으로 연다. */
export function metricHref(base: string, slug: string, date?: string | null): string {
	return `${base}/library/metrics/${slug}${date ? `?date=${date}` : ''}`;
}

/** 밴드 문구 — "평소 a–b · 최근 N일 · 표본 n일". 표본은 값이 있는 날 수, 기간은 dates 첫~끝 날짜(포함) 일수. */
export function bandNote(
	band: { p25: number; p75: number },
	values: (number | null)[],
	dates: string[]
): string {
	const n = values.filter((v) => v != null).length;
	let span = dates.length;
	if (dates.length > 1) {
		const ms = Date.parse(dates[dates.length - 1]) - Date.parse(dates[0]);
		if (Number.isFinite(ms)) span = Math.round(ms / 86400000) + 1;
	}
	return `평소 ${band.p25}–${band.p75} · 최근 ${span}일 · 표본 ${n}일`;
}
