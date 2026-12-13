#!/bin/bash
set -eu -o pipefail
case "${1:-}" in
    com.spotify.Client|com.discordapp.Discord|org.vinegarhq.Sober|com.valvesoftware.Steam|com.usebottles.bottles|com.google.Chrome) ;;
    *) exit 2 ;;
esac
app=$1
estado=${XDG_STATE_HOME:-"$HOME/.local/state"}/codut-jogos
mkdir -p "$estado"
log="$estado/flatpak-$app.log"
exec 9>"$estado/flatpak-$app.lock"
if ! flock -n 9; then
    echo 'Já existe um download em andamento para este aplicativo.' >&2
    exit 1
fi

instalar() {
    if flatpak info --user "$app" >/dev/null 2>&1; then
        flatpak update --user -y "$app"
    elif flatpak info --system "$app" >/dev/null 2>&1; then
        flatpak update --system -y "$app"
    else
        flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo || return 1
        flatpak install --user --or-update -y flathub "$app"
    fi
}
for tentativa in 1 2; do
    if instalar 2>&1 | tee "$log"; then
        if flatpak info "$app" >/dev/null 2>&1; then
            if [ -n "${CODUT_RESULTADO:-}" ]; then
                printf 'ok\n' > "$CODUT_RESULTADO"
            fi
            echo 'Aplicativo disponível.'
            exit 0
        fi
    fi
    if [ "$tentativa" = 1 ]; then
        echo 'Falha no download. Tentando novamente…'
        sleep 3
    fi
done
echo "Falha ao instalar ou atualizar $app. Veja $log" >&2
if [ -t 0 ]; then
    read -r -p 'Pressione Enter para fechar. ' resposta || true
fi
exit 1
