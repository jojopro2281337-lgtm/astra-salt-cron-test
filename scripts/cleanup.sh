#!/usr/bin/env bash

set -euo pipefail

CRON_FILE="/etc/cron.d/test_cron"
RUNTIME_FILE="/tmp/runtime.txt"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Ошибка: запустите скрипт с правами root:" >&2
  echo "  sudo bash scripts/cleanup.sh" >&2
  exit 1
fi

if [[ -e "${CRON_FILE}" ]]; then
  rm -f -- "${CRON_FILE}"
  echo "Удалён файл ${CRON_FILE}."
else
  echo "Файл ${CRON_FILE} не найден, удаление не требуется."
fi

if [[ ! -e "${RUNTIME_FILE}" ]]; then
  echo "Файл ${RUNTIME_FILE} не найден, удаление не требуется."
  exit 0
fi

runtime_answer=""
read -r -p "Удалить также ${RUNTIME_FILE}? Это удалит историю запусков. [y/N] " runtime_answer || true

case "${runtime_answer}" in
  y | Y | yes | YES | да | ДА)
    rm -f -- "${RUNTIME_FILE}"
    echo "Удалён файл ${RUNTIME_FILE}."
    ;;
  *)
    echo "Файл ${RUNTIME_FILE} сохранён."
    ;;
esac
