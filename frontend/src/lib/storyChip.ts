// 훈련 이야기 칩 → 근거 링크 순수 헬퍼. 지표 칩은 지표 상세, 활동 칩은 활동 상세로 연결한다.
// 테스트: frontend/tests/storyChip.test.mjs
import { metricDetailHref } from './metricDetail.ts';

export interface ChipTarget {
	slug?: string | null;
	activity_id?: number | null;
}

/** 칩의 링크 주소. slug 가 우선, 없으면 activity_id, 둘 다 없으면 null(링크 없는 span). */
export function chipHref(base: string, chip: ChipTarget): string | null {
	if (chip.slug) return metricDetailHref(base, chip.slug);
	if (chip.activity_id != null) return `${base}/library/${chip.activity_id}`;
	return null;
}
