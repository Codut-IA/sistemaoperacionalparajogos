#!/bin/sh
set -eu
case "${1:-}" in com.spotify.Client|com.discordapp.Discord|org.vinegarhq.Sober|com.valvesoftware.Steam) ;; *) exit 2 ;; esac
flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
flatpak install --user -y flathub "$1"
