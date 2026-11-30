"""테스트가 실데이터·비밀 파일에 닿지 않게 한다 (ADR-082).

isolate(): 데이터·설정 경로를 임시 루트로 돌린다 — 테스트 모듈이 import 되기 전(conftest import 시점)에 부른다.
install(): 저장소의 data/·config.json·.env·.mcp.json 을 열거나 만들거나 지우면 DataAccessError. 코드가 예외를 삼켜도
violations 에 남아 conftest 가 테스트(수집 중이면 세션)를 실패시킨다. 이 프로세스 안만 본다.
"""
import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO_ROOT = str(Path(__file__).resolve().parent.parent)
PROTECTED_FILES = ("config.json", ".env", ".mcp.json")
_CODE_DIRS = tuple(os.path.join(REPO_ROOT, name) + os.sep for name in ("src", "tests", "scripts"))
# 감시하는 audit 이벤트 → (경로 인자 위치, dir_fd 인자 위치)
_EVENTS = {
    "open": ((0,), ()), "sqlite3.connect": ((0,), ()), "os.listdir": ((0,), ()), "os.scandir": ((0,), ()),
    "os.mkdir": ((0,), (2,)), "os.remove": ((0,), (1,)), "os.rmdir": ((0,), (1,)), "os.rename": ((0, 1), (2, 3)),
    "shutil.rmtree": ((0,), (1,)),
}

violations: list[str] = []


class DataAccessError(RuntimeError):
    pass


def isolate() -> Path:
    """경로를 만드는 곳(db_setup·config·user_context)을 세션 임시 루트로 바꾼다."""
    root = Path(tempfile.mkdtemp(prefix="rp-test-root-"))
    atexit.register(shutil.rmtree, root, ignore_errors=True)
    (root / "data").mkdir()
    import src.db_setup as dbs
    import src.utils.config as cfg
    import src.utils.user_context as uc
    dbs._PROJECT_ROOT = root
    cfg._PROJECT_ROOT = root
    cfg._CONFIG_PATH = root / "config.json"
    uc.project_root = lambda: root
    return root


def protected(raw) -> str | None:
    """저장소의 보호 대상이면 저장소 기준 상대 경로."""
    if not isinstance(raw, (str, bytes, os.PathLike)):
        return None
    path = os.fsdecode(raw)
    if path.startswith("file:"):
        path = path[5:].split("?")[0]
    if not path or path == ":memory:":
        return None
    path = os.path.abspath(path)
    if not path.startswith(REPO_ROOT + os.sep):
        return None
    rel = path[len(REPO_ROOT) + 1:]
    return rel if rel.split(os.sep)[0] == "data" or rel in PROTECTED_FILES else None


def _caller() -> str:
    """접근을 일으킨 저장소 코드의 위치. pytest·라이브러리만의 접근이면 빈 문자열."""
    frame = sys._getframe(2)
    while frame is not None:
        name = frame.f_code.co_filename
        if name != __file__ and name.startswith(_CODE_DIRS):
            return f"{name[len(REPO_ROOT) + 1:]}:{frame.f_lineno}"
        frame = frame.f_back
    return ""


def _relative_to_dir_fd(event: str, args: tuple, path_at: int) -> bool:
    """dir_fd 기준의 이름은 현재 폴더 기준이 아니다(임시 폴더 정리의 `data` 가 저장소의 data/ 로 보인다)."""
    if any(i < len(args) and args[i] not in (None, -1) for i in _EVENTS[event][1]):
        return True
    # os.open(mode 없음)은 dir_fd 를 알려 주지 않는다 — 이름 하나뿐인 상대 경로는 판정하지 않는다.
    raw = args[path_at]
    return (event == "open" and args[1] is None and isinstance(raw, (str, bytes))
            and os.path.basename(raw) == raw)


def _audit(event: str, args: tuple) -> None:
    if event not in _EVENTS:
        return
    for i in _EVENTS[event][0]:
        rel = protected(args[i])
        if rel is None or _relative_to_dir_fd(event, args, i):
            continue
        caller = _caller()
        if caller:
            violations.append(f"{event} {rel} ({caller})")
            raise DataAccessError(f"테스트가 실데이터에 닿았다: {event} {rel} ({caller})")


_installed = False


def install() -> None:
    """audit hook 은 뺄 수 없으므로 프로세스당 한 번만 건다."""
    global _installed
    if not _installed:
        sys.addaudithook(_audit)
        _installed = True
