---
paths:
  - "src/metrics/**"
  - "src/utils/metric_*.py"
---
# 지표 계산기

- 계산기는 `CalcContext` API 로만 데이터를 읽는다. raw SQL 금지 (ADR-009).
- 데이터가 부족하면 빈 리스트를 돌려준다(예외 금지). confidence 는 `ConfidenceBuilder`.
- 선언 항목: name, display_name, description, scope_type, category, unit, requires, produces, provider(`runpulse:formula_v1`), ranges, higher_is_better. 선언하지 않은 지표를 조회·저장하지 않는다.
- 등록: `engine.py` 의 `ALL_CALCULATORS`, `utils/metric_defs_{layer1,load,misc}.py` 의 MetricDef, `python3 scripts/gen_metric_dictionary.py`
- version 을 올리면 `algo_changelog.py` 에 항목을 추가한다 (ADR-042).
- 테스트: 정상 케이스 + 데이터 부족 케이스
- 계산식 원본 `v0.2/.ai/metrics.md`, 정합성 검사 `python3 scripts/check_data_consistency.py`
