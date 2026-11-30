"""DEV-OPS-01: every ./village instance has its own PID file (database file + port), so a
scratch server can never stop or shadow the live village."""

from __future__ import annotations

import os
import socket
import subprocess
from pathlib import Path

from app.config import ROOT_DIR

VILLAGE = ROOT_DIR / "village"
VENV_PY = ROOT_DIR / ".venv" / "bin" / "python"
LIVE_PID = ROOT_DIR / "run" / "village.pid"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _instance_env(tmp: Path, port: int) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("VILLAGE_")}
    tmp.mkdir(parents=True, exist_ok=True)
    env_file = tmp / ".env"
    env_file.write_text("VILLAGE_SECRET_KEY=test-secret-key-0123456789abcdef\n", encoding="utf-8")
    env_file.chmod(0o600)
    env.update(
        VILLAGE_ENV_FILE=str(env_file),
        VILLAGE_DB_PATH=str(tmp / "village.db"),
        VILLAGE_PORT=str(port),
        VILLAGE_LOG_DIR=str(tmp / "logs"),
        VILLAGE_FRONTEND_DIST=str(tmp / "dist"),
        VILLAGE_SCHEDULER="0",
        VILLAGE_TASK_WORKER="0",
    )
    return env


def _village(env: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(VILLAGE), *args], env=env, capture_output=True, text=True, timeout=60)


def _pid_file_line(status_out: str) -> str:
    return next(line.split(":", 1)[1].strip() for line in status_out.splitlines() if "PID file:" in line)


def test_pid_file_depends_on_database_and_port(tmp_path: Path) -> None:
    a = _instance_env(tmp_path / "a", 18401)
    b = _instance_env(tmp_path / "b", 18402)
    same_db_other_port = dict(a, VILLAGE_PORT="18403")
    files = set()
    for env in (a, b, same_db_other_port):
        out = _village(env, "status")
        assert out.returncode == 3, out.stdout + out.stderr  # stopped
        path = _pid_file_line(out.stdout)
        assert path.startswith(str(ROOT_DIR / "run" / "village-")), path
        assert path != str(LIVE_PID)
        files.add(path)
    assert len(files) == 3


def test_two_instances_start_and_stop_independently(tmp_path: Path) -> None:
    assert VENV_PY.exists(), "needs the project .venv (./village setup)"
    live_before = LIVE_PID.read_text() if LIVE_PID.exists() else None
    envs = [_instance_env(tmp_path / name, _free_port()) for name in ("a", "b")]
    for env in envs:
        migrate = subprocess.run(
            [str(VENV_PY), "-m", "alembic", "upgrade", "head"],
            cwd=ROOT_DIR / "backend", env=env, capture_output=True, text=True, timeout=60,
        )
        assert migrate.returncode == 0, migrate.stderr
    a, b = envs
    try:
        started_a = _village(a, "start")
        assert started_a.returncode == 0, started_a.stdout + started_a.stderr
        # b is a different instance: a running does not make b "already running"
        started_b = _village(b, "start")
        assert started_b.returncode == 0, started_b.stdout + started_b.stderr
        status_a, status_b = _village(a, "status"), _village(b, "status")
        assert status_a.returncode == 0 and status_b.returncode == 0
        assert _pid_file_line(status_a.stdout) != _pid_file_line(status_b.stdout)
        assert f":{a['VILLAGE_PORT']}" in status_a.stdout and f":{b['VILLAGE_PORT']}" in status_b.stdout

        # stopping a leaves b running
        stopped_a = _village(a, "stop")
        assert stopped_a.returncode == 0 and "stopped (PID" in stopped_a.stdout
        assert _village(a, "status").returncode == 3
        assert _village(b, "status").returncode == 0
    finally:
        _village(a, "stop")
        _village(b, "stop")
    assert _village(b, "status").returncode == 3
    # the live village's PID file was never touched
    assert (LIVE_PID.read_text() if LIVE_PID.exists() else None) == live_before


def test_stop_refuses_without_valid_config(tmp_path: Path) -> None:
    env = {k: v for k, v in os.environ.items() if not k.startswith("VILLAGE_")}
    env["VILLAGE_ENV_FILE"] = str(tmp_path / "missing.env")
    env["VILLAGE_DB_PATH"] = str(tmp_path / "x.db")
    result = _village(env, "stop")
    assert result.returncode != 0
    assert "PID file is unknown" in result.stderr
