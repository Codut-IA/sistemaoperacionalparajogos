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

dest=/usr/local/lib/codut-jogos
install -d -m 755 "$dest/icons" /etc/lightdm/lightdm.conf.d /usr/share/xsessions /etc/sudoers.d /usr/local/sbin /usr/share/xdg-desktop-portal
for f in sessao.sh aplicativos.py windows.py steam.py steam-sessao.sh uncharted.py vincular.py voltar.py flatpak-instalar.sh menu.sh atualizar-terminal.sh; do
    install -m 755 "$base/$f" "$dest/$f"
done
for f in openbox.xml tint2rc jgmenurc desktop-items.conf; do install -m 644 "$base/$f" "$dest/$f"; done
install -D -m 644 "$base/themerc" /usr/local/share/themes/Codut-Noite/openbox-3/themerc
install -D -m 644 "$base/gtk-settings.ini" "$dest/xdg/gtk-3.0/settings.ini"
install -m 644 "$base"/icons/*.svg "$dest/icons/"
rsvg-convert -w 1920 -h 1080 -o "$dest/fundo.novo.png" "$base/fundo.svg"
mv "$dest/fundo.novo.png" "$dest/fundo.png"
install -m 755 "$base/atualizar.sh" /usr/local/sbin/codut-atualizar
python3 "$dest/aplicativos.py" instalar-entradas
update-desktop-database /usr/local/share/applications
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
trap 'rm -f "$regra"' EXIT
# Somente estes dois programas, sem argumentos, podem ser chamados sem senha.
printf '%s ALL=(root) NOPASSWD: %s/voltar.py "", %s/vincular.py ""\n' "$user" "$dest" "$dest" > "$regra"
visudo -cf "$regra"
install -m 440 "$regra" /etc/sudoers.d/codut-jogos
systemctl enable lightdm.service
systemctl set-default graphical.target
echo 'Codut Jogos instalado. A próxima sessão abrirá a área de trabalho.'
