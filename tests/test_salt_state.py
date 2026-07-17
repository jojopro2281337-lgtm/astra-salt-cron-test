"""Статические проверки Salt State без запуска SaltStack и прав root."""

from functools import lru_cache
from pathlib import Path
import re

import yaml


STATE_PATH = Path(__file__).resolve().parents[1] / "salt" / "test_cron" / "init.sls"


@lru_cache
def load_state() -> dict:
    """Загрузить SLS как обычный YAML-файл."""
    state = yaml.safe_load(STATE_PATH.read_text(encoding="utf-8"))
    assert isinstance(state, dict), "Salt State должен содержать YAML-словарь"
    return state


@lru_cache
def managed_parameters() -> dict:
    """Найти параметры единственного объявления file.managed."""
    declarations = []

    for state_body in load_state().values():
        if isinstance(state_body, dict) and "file.managed" in state_body:
            declarations.append(state_body["file.managed"])

    assert len(declarations) == 1, "Ожидается одно объявление file.managed"
    declaration = declarations[0]

    if isinstance(declaration, dict):
        return declaration

    assert isinstance(declaration, list), "Параметры file.managed должны быть списком"
    parameters = {}
    for item in declaration:
        assert isinstance(item, dict), (
            "Каждый параметр file.managed должен быть словарём"
        )
        parameters.update(item)
    return parameters


def cron_contents() -> str:
    """Вернуть встроенное содержимое управляемого cron-файла."""
    contents = managed_parameters().get("contents")
    assert isinstance(contents, str), (
        "Для cron-файла требуется строковый параметр contents"
    )
    return contents


def cron_job_lines() -> list[str]:
    """Отделить задания cron от пустых строк, комментариев и переменных окружения."""
    jobs = []
    environment_variable = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\s*=")

    for raw_line in cron_contents().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or environment_variable.match(line):
            continue
        jobs.append(line)

    return jobs


def single_cron_job() -> str:
    """Вернуть единственное cron-задание из управляемого файла."""
    jobs = cron_job_lines()
    assert len(jobs) == 1, "В cron-файле должно быть ровно одно задание"
    return jobs[0]


def split_cron_job() -> tuple[list[str], str, str]:
    """Разделить cron-строку на расписание, пользователя и команду."""
    fields = single_cron_job().split(maxsplit=6)
    assert len(fields) == 7, "Ожидаются пять полей расписания, пользователь и команда"
    return fields[:5], fields[5], fields[6]


def test_state_uses_file_managed() -> None:
    assert managed_parameters()


def test_managed_file_attributes() -> None:
    parameters = managed_parameters()

    assert parameters.get("name") == "/etc/cron.d/test_cron"
    assert parameters.get("user") == "root"
    assert parameters.get("group") == "root"
    assert str(parameters.get("mode")) == "0644"


def test_cron_environment_is_present() -> None:
    contents = cron_contents()

    assert re.search(r"(?m)^\s*SHELL\s*=\s*/bin/bash\s*$", contents)
    assert re.search(
        r"(?m)^\s*PATH\s*=\s*"
        r"/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin\s*$",
        contents,
    )


def test_cron_schedule_and_user() -> None:
    schedule, user, _ = split_cron_job()

    assert schedule == ["*/5", "*", "*", "*", "*"]
    assert user == "root"


def test_cron_command_records_runtime() -> None:
    _, _, command = split_cron_job()

    assert re.search(r"^/usr/bin/date\s+--iso-8601=seconds(?:\s|$)", command)
    assert re.search(r">>\s*/tmp/runtime\.txt(?:\s|$)", command)
    assert re.search(r"2>&1\s*$", command)


def test_cron_command_has_no_percent_signs() -> None:
    _, _, command = split_cron_job()

    assert "%" not in command


def test_cron_job_occurs_once() -> None:
    expected_job = re.compile(
        r"^\*/5\s+\*\s+\*\s+\*\s+\*\s+root\s+"
        r"/usr/bin/date\s+--iso-8601=seconds\s+"
        r">>\s+/tmp/runtime\.txt\s+2>&1$"
    )

    assert sum(bool(expected_job.match(line)) for line in cron_job_lines()) == 1


def test_contents_and_sls_end_with_newline() -> None:
    assert cron_contents().endswith("\n")
    assert STATE_PATH.read_bytes().endswith(b"\n")
