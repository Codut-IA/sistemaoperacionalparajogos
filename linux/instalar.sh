#!/bin/sh
set -eu
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
export LC_ALL=C
. /etc/os-release
[ "$(id -u)" = 0 ] && [ "$ID" = debian ] && [ "${VERSION_CODENAME:-}" = trixie ] &&
    [ "$(dpkg --print-architecture)" = amd64 ] || { echo "Execute como root no Debian 13 amd64." >&2; exit 1; }
base=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
user=$(getent passwd 1000 | cut -d: -f1)
case "$user" in ''|*[!a-zA-Z0-9_-]*) echo 'Crie a conta normal do Debian antes de instalar.' >&2; exit 1;; esac

dest=/usr/local/lib/codut-jogos
if [ "${1:-}" = --somente-kit ]; then
    cmp -s "$base/pacotes.txt" "$dest/pacotes.txt" || { echo 'Atualize as dependências pelo menu.' >&2; exit 1; }
else
    dpkg --add-architecture i386
    sh "$base/fontes.sh"
    apt-get -o Acquire::Retries=3 update
    if ! apt-cache policy steam-installer | grep -Eq 'Candidate: [[:digit:]]' ||
       ! apt-cache policy firmware-amd-graphics | grep -Eq 'Candidate: [[:digit:]]'; then
        # Espelho personalizado sem contrib. Use a chave oficial instalada no Debian.
        key=/usr/share/keyrings/debian-archive-keyring.pgp
        [ -e "$key" ] || key=/usr/share/keyrings/debian-archive-keyring.gpg
        printf 'Types: deb\nURIs: https://deb.debian.org/debian\nSuites: trixie\nComponents: main contrib non-free non-free-firmware\nSigned-By: %s\n' "$key" > /etc/apt/sources.list.d/codut-jogos.sources
        apt-get -o Acquire::Retries=3 update
    fi
    xargs -a "$base/pacotes.txt" apt-get -o Acquire::Retries=3 install -y --no-install-recommends
fi

install -d -m 755 /usr/local/lib /usr/local/share/applications /usr/local/sbin
novo=$(mktemp -d /usr/local/lib/.codut-novo.XXXXXXXX)
trap 'rm -rf -- "$novo"' EXIT
chmod 755 "$novo"
install -d -m 755 "$novo/icons"
for f in sessao.sh aplicativos.py windows.py steam.py steam-sessao.sh uncharted.py vincular.py voltar.py flatpak-instalar.sh menu.sh atualizar-terminal.sh roblox.sh atualizar-apps.sh; do
    install -m 755 "$base/$f" "$novo/$f"
done
for f in openbox.xml tint2rc jgmenurc desktop-items.conf pacotes.txt atualizar.py; do
    install -m 644 "$base/$f" "$novo/$f"
done
install -D -m 644 "$base/gtk-settings.ini" "$novo/xdg/gtk-3.0/settings.ini"
install -m 644 "$base"/icons/*.svg "$novo/icons/"
rsvg-convert -w 1920 -h 1080 -o "$novo/fundo.png" "$base/fundo.svg"
python3 -m compileall -q "$novo"
python3 "$novo/aplicativos.py" instalar-entradas
desktop-file-validate "$novo"/entradas/*.desktop

# A sessão só encontra a árvore completa, mesmo durante uma atualização manual.
install -D -m 644 "$base/themerc" /usr/local/share/themes/Codut-Noite/openbox-3/themerc
install -m 644 "$novo"/entradas/*.desktop /usr/local/share/applications/
update-desktop-database /usr/local/share/applications
if [ -d "$dest" ]; then
    mv --exchange -T "$novo" "$dest"
else
    mv -T "$novo" "$dest"
fi
install -m 755 "$base/atualizar.sh" /usr/local/sbin/codut-atualizar
if [ "${1:-}" = --somente-kit ]; then
    exit 0
fi

install -d -m 755 /etc/lightdm/lightdm.conf.d /usr/share/xsessions /etc/sudoers.d /usr/share/xdg-desktop-portal
for f in codut-atualizar.timer codut-atualizar.service codut-aplicar.service; do
    install -D -m 644 "$base/$f" "/etc/systemd/system/$f"
done
install -D -m 644 "$base/codut-aplicativos.service" /etc/systemd/user/codut-aplicativos.service
if [ -d /run/systemd/system ]; then systemctl daemon-reload; fi
if [ ! -e /etc/codut-sem-atualizacao-automatica ]; then
    systemctl enable codut-atualizar.timer codut-aplicar.service
    if [ -d /run/systemd/system ]; then systemctl start codut-atualizar.timer; fi
fi
printf '[preferred]\ndefault=gtk\n' > /usr/share/xdg-desktop-portal/codut-portals.conf
cat > /usr/share/xsessions/codut-jogos.desktop <<'DESKTOP'
[Desktop Entry]
Name=Codut Jogos
Type=Application
Exec=/usr/local/lib/codut-jogos/sessao.sh
DESKTOP
printf '[Seat:*]\ngreeter-session=lightdm-gtk-greeter\nuser-session=codut-jogos\nautologin-user=%s\nautologin-user-timeout=0\nautologin-session=codut-jogos\n' "$user" > /etc/lightdm/lightdm.conf.d/90-codut-jogos.conf
if getent group autologin >/dev/null; then usermod -a -G autologin "$user"; fi
regra=$(mktemp)
trap 'rm -f "$regra"; rm -rf -- "$novo"' EXIT
# Somente estes dois programas, sem argumentos, podem ser chamados sem senha.
printf '%s ALL=(root) NOPASSWD: %s/voltar.py "", %s/vincular.py ""\n' "$user" "$dest" "$dest" > "$regra"
visudo -cf "$regra"
install -m 440 "$regra" /etc/sudoers.d/codut-jogos
systemctl enable lightdm.service
systemctl set-default graphical.target
echo 'Codut Jogos instalado. A próxima sessão abrirá a área de trabalho.'
