#!/usr/bin/env bash
# Настройка и запуск Diasporain на сервере (Ubuntu). Запускается из deploy.bat с компьютера,
# можно и вручную:  bash /root/diaspora/deploy/server_setup.sh
# Скрипт можно запускать сколько угодно раз: что уже сделано, он пропускает.
set -euo pipefail

APP_DIR="${APP_DIR:-/root/diaspora}"
cd "$APP_DIR"

say() { printf '\n=== %s ===\n' "$1"; }

ask() {  # ask "Вопрос" ИМЯ_ПЕРЕМЕННОЙ [обязательно=1]
    local answer=""
    while true; do
        read -r -p "$1: " answer || true
        answer="$(printf '%s' "$answer" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
        if [ -n "$answer" ] || [ "${3:-1}" = "0" ]; then break; fi
        echo "Это поле нужно заполнить."
    done
    printf -v "$2" '%s' "$answer"
}

random() { head -c 64 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c "$1"; }

make_env() {
    say "Настройки сайта (спрашиваются один раз, сохраняются в $APP_DIR/.env)"
    local domain token admins contact operator
    ask "Домен сайта без https://, например diaspora.example" domain
    domain="$(printf '%s' "$domain" | tr 'A-Z' 'a-z' | sed -E 's#^https?://##; s#/.*$##')"
    ask "Токен бота от @BotFather" token
    ask "Твой Telegram ID (цифры; узнать у @userinfobot)" admins
    ask "Контакт для связи на сайте: @username или e-mail" contact
    ask "Кто отвечает за данные (имя или компания) — для страницы «Конфиденциальность»" operator
    local admin_path="office-$(random 6 | tr 'A-Z' 'a-z')/"
    umask 077
    cat > .env <<ENV
# Создано deploy/server_setup.sh. Менять: nano $APP_DIR/.env, затем снова запустить скрипт.
DJANGO_SECRET_KEY=$(random 60)
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

POSTGRES_DB=community
POSTGRES_USER=community
POSTGRES_PASSWORD=$(random 24)

PROJECT_NAME=Diasporain
SITE_DOMAIN=$domain
SITE_URL=https://$domain
ADMIN_PATH=$admin_path
SITE_DEFAULT_LANG=ru

TELEGRAM_BOT_TOKEN=$token
TELEGRAM_BOT_USERNAME=
TELEGRAM_ADMIN_IDS=$admins
ADMIN_LANGUAGE=ru
PRIVACY_URL=
SUPPORT_CONTACT=$contact
OPERATOR_NAME=$operator

ANTHROPIC_API_KEY=
LLM_MODEL=claude-haiku-5-5

WORKER_INTERVAL_SECONDS=30
DIGEST_WEEKDAY=6
DIGEST_HOUR=18
TIME_ZONE=Europe/Budapest
OWNER_REPORT_DAYS=30
GEOCODING_ENABLED=1

SENTRY_DSN=
ENV
    chmod 600 .env
    echo "Настройки сохранены."
}

env_value() { grep -E "^$1=" .env | head -n 1 | cut -d= -f2-; }

setup_swap() {
    local ram_mb
    ram_mb="$(awk '/MemTotal/ {print int($2 / 1024)}' /proc/meminfo)"
    if [ "$ram_mb" -lt 1900 ] && [ -z "$(swapon --show --noheadings 2>/dev/null)" ]; then
        say "Мало памяти ($ram_mb МБ) — добавляю 2 ГБ подкачки"
        if [ ! -f /swapfile ]; then
            fallocate -l 2G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=2048
            chmod 600 /swapfile
            mkswap /swapfile >/dev/null
        fi
        swapon /swapfile
        grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
    fi
}

setup_docker() {
    if ! command -v docker >/dev/null 2>&1; then
        say "Устанавливаю Docker (несколько минут)"
        curl -fsSL https://get.docker.com | sh
    fi
    docker compose version >/dev/null
}

setup_firewall() {
    command -v ufw >/dev/null 2>&1 || return 0
    local ssh_port="${SSH_CONNECTION##* }"
    ufw allow "${ssh_port:-22}/tcp" >/dev/null
    ufw allow 80/tcp >/dev/null
    ufw allow 443/tcp >/dev/null
    ufw --force enable >/dev/null
}

check_dns() {
    local domain server_ip domain_ip
    domain="$(env_value SITE_DOMAIN)"
    server_ip="$(curl -4 -fsS --max-time 8 https://api.ipify.org 2>/dev/null || true)"
    domain_ip="$(getent ahostsv4 "$domain" 2>/dev/null | awk 'NR == 1 {print $1}' || true)"
    if [ -n "$server_ip" ] && [ "$server_ip" != "$domain_ip" ]; then
        echo
        echo "[!] Домен $domain пока не указывает на этот сервер ($server_ip); сейчас он указывает на: ${domain_ip:-никуда}."
        echo "    У регистратора домена нужна запись типа A: имя @, значение $server_ip."
        echo "    Сайт запустится, но по https откроется только когда запись заработает (обычно 5–30 минут)."
    fi
}

start_app() {
    say "Собираю и запускаю (первый раз 5–10 минут)"
    docker compose up -d --build --remove-orphans
    # Файл настроек Caddy заменён новым — нужен перезапуск, чтобы он его перечитал. Сначала проверяем файл:
    # с ошибкой в нём веб-сервер не поднялся бы и сайт перестал бы открываться.
    if timeout 120 docker compose run --rm --no-deps -T caddy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/tmp/caddy-check.log 2>&1; then
        docker compose restart caddy >/dev/null 2>&1 || true
    else
        echo
        echo "[!] Caddyfile не прошёл проверку — веб-сервер оставлен на прежних настройках, сайт работает."
        echo "    Отправьте эти строки Claude:"
        tail -n 12 /tmp/caddy-check.log
    fi
    docker image prune -f >/dev/null 2>&1 || true
}

ensure_admin() {
    local has_admin
    has_admin="$(docker compose exec -T web python manage.py shell -c \
        "from django.contrib.auth import get_user_model as u; print('yes' if u().objects.filter(is_superuser=True).exists() else 'no')" \
        2>/dev/null | tail -n 1 || true)"
    if [ "$has_admin" = "no" ]; then
        say "Логин и пароль для админки (придумай сам; e-mail можно пропустить клавишей Enter)"
        docker compose exec web python manage.py createsuperuser || echo "[!] Админ не создан. Позже: docker compose exec web python manage.py createsuperuser"
    fi
}

setup_backups() {
    local marker="# diaspora backups"
    crontab -l 2>/dev/null | grep -qF "$marker" && return 0
    {
        crontab -l 2>/dev/null || true
        echo "$marker"
        echo "0 3 * * * cd $APP_DIR && mkdir -p backups && docker compose exec -T db pg_dump -U community community | gzip > backups/db-\$(date +\\%F).sql.gz"
        echo "10 3 * * * cd $APP_DIR && rm -rf backups/media && docker compose cp web:/app/media backups/media && find backups -name 'db-*.sql.gz' -mtime +14 -delete"
    } | crontab -
    echo "Ночные копии базы и фото включены (папка $APP_DIR/backups)."
}

main() {
    # файлы пришли с Windows: на всякий случай убираем её окончания строк
    sed -i 's/\r$//' Caddyfile Dockerfile docker-compose.yml .dockerignore 2>/dev/null || true
    setup_swap
    setup_docker
    setup_firewall
    [ -f .env ] || make_env
    # сервис переименован: старое название в настройках меняем на новое
    sed -i 's/^PROJECT_NAME=Diaspora$/PROJECT_NAME=Diasporain/' .env
    check_dns
    start_app
    ensure_admin
    setup_backups
    say "Состояние"
    docker compose ps --format 'table {{.Service}}\t{{.Status}}' || docker compose ps
    local domain admin_path
    domain="$(env_value SITE_DOMAIN)"
    admin_path="$(env_value ADMIN_PATH)"
    echo
    echo "Сайт:    https://$domain"
    echo "Админка: https://$domain/$admin_path"
    echo "Логи:    cd $APP_DIR && docker compose logs --tail=50 web bot worker migrate caddy"
}

if [ "${1:-}" != "--source-only" ]; then
    main
fi
