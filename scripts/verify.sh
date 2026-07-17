#!/usr/bin/env bash

set -euo pipefail

if [[ "$(uname -s)" != "Linux" ]]; then
  echo "Ошибка: проверка поддерживается только в Linux." >&2
  exit 1
fi

if ! command -v salt-call >/dev/null 2>&1; then
  echo "Ошибка: команда salt-call не найдена. Установите SaltStack и повторите проверку." >&2
  exit 1
fi

if ! command -v sudo >/dev/null 2>&1; then
  echo "Ошибка: команда sudo не найдена. Она нужна для применения Salt State." >&2
  exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
CRON_FILE="/etc/cron.d/test_cron"
EXPECTED_CRON_LINE='*/5 * * * * root /usr/bin/date --iso-8601=seconds >> /tmp/runtime.txt 2>&1'

echo "Применение Salt State test_cron в локальном режиме..."
sudo salt-call --local \
  --file-root="${PROJECT_ROOT}/salt" \
  state.apply test_cron

echo "Проверка созданного cron-файла..."

if [[ ! -f "${CRON_FILE}" ]]; then
  echo "Ошибка: файл ${CRON_FILE} не создан." >&2
  exit 1
fi

owner="$(stat -c '%U' "${CRON_FILE}")"
group="$(stat -c '%G' "${CRON_FILE}")"
mode="$(stat -c '%a' "${CRON_FILE}")"

if [[ "${owner}" != "root" ]]; then
  echo "Ошибка: владелец ${CRON_FILE} — ${owner}, ожидался root." >&2
  exit 1
fi

if [[ "${group}" != "root" ]]; then
  echo "Ошибка: группа ${CRON_FILE} — ${group}, ожидалась root." >&2
  exit 1
fi

if [[ "${mode}" != "644" ]]; then
  echo "Ошибка: права ${CRON_FILE} — ${mode}, ожидались 0644." >&2
  exit 1
fi

if ! grep -Fqx -- "${EXPECTED_CRON_LINE}" "${CRON_FILE}"; then
  echo "Ошибка: ожидаемая cron-строка не найдена в ${CRON_FILE}." >&2
  exit 1
fi

echo "Проверка завершена успешно: ${CRON_FILE} существует и имеет ожидаемые параметры."
echo
echo "Команды для ручной проверки:"
echo "  sudo cat /etc/cron.d/test_cron"
echo "  sudo systemctl status cron"
echo "  sudo tail -f /tmp/runtime.txt"
