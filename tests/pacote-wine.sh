#!/bin/sh
# Teste em Debian amd64 com wine64, wixl, msitools, gcc-mingw-w64-x86-64 e um DISPLAY.
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
export WINEPREFIX="$tmp/prefixo" WINEDEBUG=-all
cat > teste.c <<'C'
#include <stdio.h>
int main(void) { puts("CODUT-EXE-OK"); return 0; }
C
x86_64-w64-mingw32-gcc -s -o "Programa de teste.exe" teste.c
cat > teste.wxs <<'XML'
<Wix xmlns="http://schemas.microsoft.com/wix/2006/wi">
  <Product Id="*" Name="Teste Codut" Language="1033" Version="1.0.0" Manufacturer="Codut"
           UpgradeCode="8BB67AD4-9B01-40C0-908C-C6BDAA539EDE">
    <Package InstallerVersion="200" Compressed="yes" InstallScope="perMachine"/>
    <Media Id="1" Cabinet="dados.cab" EmbedCab="yes"/>
    <Directory Id="TARGETDIR" Name="SourceDir">
      <Directory Id="ProgramFiles64Folder">
        <Directory Id="APPDIR" Name="Teste Codut">
          <Component Id="App" Guid="4568E17B-DF6B-4B8C-B93E-89B9AC8FEFC9" Win64="yes">
            <File Id="Programa" Source="Programa de teste.exe" KeyPath="yes"/>
          </Component>
        </Directory>
      </Directory>
    </Directory>
    <Feature Id="Completo" Level="1"><ComponentRef Id="App"/></Feature>
  </Product>
</Wix>
XML
wixl -a x64 -o "Instalar teste.msi" teste.wxs
sed 's/EmbedCab="yes"/EmbedCab="no"/' teste.wxs > externo.wxs
wixl -a x64 -o "Instalar com CAB.msi" externo.wxs
# O wixl gera o MSI externo, mas o CAB é separado a partir da mesma carga.
msiinfo extract "Instalar teste.msi" dados.cab > dados.cab
test -s dados.cab
msiinfo export "Instalar com CAB.msi" Media | tr -d '\r' | grep -F 'dados.cab'
PYTHONPATH="$base/linux" python3 - <<'PY'
from pathlib import Path
from windows import empacotar
for instalador in (Path("Programa de teste.exe"), Path("Instalar teste.msi")):
    empacotar(instalador, instalador.with_suffix(".deb"))
empacotar(Path("Instalar com CAB.msi"), Path("conjunto.deb"), [Path("dados.cab")])
PY
for deb in ./*.deb; do dpkg-deb -x "$deb" extraido; done
set -- extraido/usr/share/codut-windows/*/*.exe
wine "$PWD/$1" | tr -d '\r' | grep -Fx CODUT-EXE-OK
set -- extraido/usr/share/codut-windows/*/*.msi
wine msiexec /i "$(winepath -w "$PWD/$1")" /qn
wine "$WINEPREFIX/drive_c/Program Files/Teste Codut/Programa de teste.exe" | tr -d '\r' | grep -Fx CODUT-EXE-OK
wineserver -w
export WINEPREFIX="$tmp/verificacao-wine"
mkdir -p "$WINEPREFIX"
wineserver -p15
pgrep -u "$(id -u)" -r R,S,D,T,t,I -lx 'wineserver(32|64)?'
XDG_STATE_HOME="$tmp/estado" FLATPAK_USER_DIR="$tmp/flatpak" sh "$base/linux/atualizar-apps.sh" > "$tmp/adiamento"
grep -F 'Cliente de jogo ativo.' "$tmp/adiamento"
test ! -e "$tmp/estado/codut-jogos/apps-dia"
wineserver -k
set -- extraido/opt/codut-windows/*/*.msi
export WINEPREFIX="$tmp/externo"
wine msiexec /i "$(winepath -w "$PWD/$1")" /qn
wine "$WINEPREFIX/drive_c/Program Files/Teste Codut/Programa de teste.exe" | tr -d '\r' | grep -Fx CODUT-EXE-OK
wineserver -w
