---
paths:
  - "scripts/console/**"
  - "scripts/audit/**"
  - "scripts/autopilot/**"
  - "scripts/runner/**"
---
# 콘솔·감사·오토파일럿·작업자 실행기

- 수정은 `RunPulse-console` 폴더에서만 한다. 테스트는 `scripts/test_ops.sh`.
- 코드를 고치기 전에 `.claude/autopilot/PAUSE` 를 만들고 끝나면 지운다. 원래 있던 `PAUSE`·`STOP` 은 지우지 않는다.
- 오토파일럿은 재설계까지 중지 상태다. 사용자 지시 없이 오토파일럿·감사를 실행하지 않는다.
- 라이브 큐 `v0.3/data/phase-7-ui-renewal/BACKLOG.md` 변경을 코드 커밋에 섞지 않는다.
- 작업자 실행기: `python3 -m scripts.runner {run,image,verify,cleanup}`
- 코드 리뷰 기준: `scripts/autopilot/REVIEW.md`
