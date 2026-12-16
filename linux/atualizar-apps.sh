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
uid=$(id -u)
adiar_se_jogando() {
    if pgrep -u "$uid" -r R,S,D,T,t,I -x 'steam|sober|sober_services|bottles|wineserver(32|64)?|bb-probe' >/dev/null; then
        echo 'Cliente de jogo ativo. Verificação adiada para o próximo login.'
        exit 0
    else
        rc=$?
        [ "$rc" -eq 1 ] || exit "$rc"
    fi
}
adiar_se_jogando
for app in org.vinegarhq.Sober com.usebottles.bottles; do
    if flatpak info --user "$app" >/dev/null 2>&1; then
        adiar_se_jogando
        flock -n "$estado/flatpak-$app.lock" flatpak update --user --noninteractive -y "$app"
    fi
done
printf '%s\n' "$hoje" > "$estado/apps-dia"
