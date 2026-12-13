#!/bin/sh
# Uma tentativa por dia ao entrar no Codut, sem instalar programas opcionais.
set -eu
estado=${XDG_STATE_HOME:-"$HOME/.local/state"}/codut-jogos
mkdir -p "$estado"
exec 9>"$estado/atualizar-apps.lock"
flock -n 9 || exit 0
hoje=$(date +%F)
if [ -f "$estado/apps-dia" ] && [ "$(cat "$estado/apps-dia")" = "$hoje" ]; then
    exit 0
fi
if pgrep -u "$(id -u)" -x 'steam|sober|sober_services|bottles|wineserver|bb-probe' >/dev/null; then
    exit 0
fi
for app in org.vinegarhq.Sober com.usebottles.bottles; do
    if flatpak info --user "$app" >/dev/null 2>&1; then
        flock -n "$estado/flatpak-$app.lock" flatpak update --user --noninteractive -y "$app"
    fi
done
printf '%s\n' "$hoje" > "$estado/apps-dia"
