#!/usr/bin/python3
"""Abrir instaladores Windows na conta de jogos ou distribuí-los em um .deb do Codut."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata

from aplicativos import executar_flatpak

PACOTES = Path("/usr/share/codut-windows")
LAUNCHER = "/usr/local/lib/codut-jogos/windows.py"
TIPOS = {".exe": b"MZ", ".msi": bytes.fromhex("d0cf11e0a1b11ae1")}
FILTRO = "--file-filter=Programas Windows | *.[Ee][Xx][Ee] *.[Mm][Ss][Ii]"


def escolher(*opcoes):
    r = subprocess.run(["zenity", *opcoes], stdout=subprocess.PIPE, text=True)
    if r.returncode == 1:
        return None
    r.check_returncode()
    return r.stdout.removesuffix("\n")


def validar(arquivo):
    if not arquivo.is_file() or arquivo.suffix.lower() not in TIPOS:
        raise ValueError("Escolha um arquivo .exe ou .msi.")
    with arquivo.open("rb") as entrada:
        if not entrada.read(8).startswith(TIPOS[arquivo.suffix.lower()]):
            raise ValueError("O conteúdo do arquivo não corresponde à extensão .exe ou .msi.")


def empacotar(arquivo, destino):
    validar(arquivo)
    if destino.suffix.lower() != ".deb":
        raise ValueError("Use a extensão .deb para o pacote de saída.")
    if any(not c.isprintable() for c in arquivo.name):
        raise ValueError("Renomeie o instalador para remover caracteres de controle.")
    slug = unicodedata.normalize("NFKD", arquivo.stem).encode("ascii", "ignore").decode().lower()
    slug = re.sub("[^a-z0-9]+", "-", slug).strip("-")[:48] or "programa"
    with tempfile.TemporaryDirectory(prefix=".codut-", dir=destino.parent) as tmp:
        raiz = Path(tmp) / "pacote"
        controle = raiz / "DEBIAN"
        controle.mkdir(parents=True)
        copia = Path(tmp) / "instalador"
        resumo = hashlib.sha256()
        with arquivo.open("rb") as entrada, copia.open("wb") as saida:
            while bloco := entrada.read(1024 * 1024):
                resumo.update(bloco)
                saida.write(bloco)
        pacote = f"codut-win-{slug}-{resumo.hexdigest()[:16]}"
        dados = raiz / PACOTES.relative_to("/") / pacote
        dados.mkdir(parents=True)
        copia.rename(dados / arquivo.name)
        (controle / "control").write_text(
            f"Package: {pacote}\nVersion: 1.0\nArchitecture: all\nSection: misc\nPriority: optional\n"
            "Maintainer: Codut Jogos <codut@localhost>\nDepends: flatpak\n"
            "Description: Instalador Windows para abrir no Codut Jogos com Bottles\n", encoding="utf-8")
        apps = raiz / "usr/share/applications"
        apps.mkdir(parents=True)
        nome = arquivo.stem.replace("\\", "\\\\")
        (apps / f"{pacote}.desktop").write_text(
            f"[Desktop Entry]\nType=Application\nName=Abrir {nome}\nTryExec={LAUNCHER}\n"
            f"Exec={LAUNCHER} --pacote {pacote}\nIcon=application-x-executable\n"
            "Terminal=false\nCategories=Utility;\n", encoding="utf-8")
        # Os arquivos instalados pelo dpkg precisam ser legíveis mesmo com umask 077.
        for item in (raiz, *raiz.rglob("*")):
            item.chmod(0o755 if item.is_dir() else 0o644)
        resultado = Path(tmp) / "resultado.deb"
        subprocess.run(["dpkg-deb", "--root-owner-group", "-Znone", "--build", str(raiz), str(resultado)],
                       check=True)
        resultado.replace(destino)


def instalador_do_pacote(pacote):
    if not re.fullmatch(r"codut-win-[a-z0-9-]+-[a-f0-9]{16}", pacote):
        raise ValueError("Identificador de pacote inválido.")
    itens = list((PACOTES / pacote).iterdir())
    if len(itens) != 1 or not itens[0].is_file():
        raise ValueError("Pacote incompleto. Reinstale o arquivo .deb.")
    return itens[0]


def escolher_instalado():
    linhas = []
    for pasta in sorted(PACOTES.glob("codut-win-*")):
        arquivo = instalador_do_pacote(pasta.name)
        linhas.extend([pasta.name, arquivo.name])
    if not linhas:
        subprocess.run(["zenity", "--info", "--text=Nenhum instalador empacotado instalado pelo Debian."])
        return None
    return escolher("--list", "--title=Instaladores empacotados", "--column=Pacote", "--column=Arquivo",
                    "--hide-column=1", "--print-column=1", "--", *linhas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arquivo", nargs="?", type=Path)
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--empacotar", action="store_true")
    modo.add_argument("--instalados", action="store_true")
    modo.add_argument("--pacote")
    args = parser.parse_args()
    if os.geteuid() == 0:
        raise ValueError("Abra Programas Windows na área de trabalho da sua conta de jogos.")
    if args.arquivo and (args.instalados or args.pacote):
        parser.error("Escolha um arquivo ou um pacote já instalado.")
    pacote = args.pacote
    if args.instalados:
        pacote = escolher_instalado()
        if not pacote:
            return
    arquivo = instalador_do_pacote(pacote) if pacote else args.arquivo
    if arquivo is None:
        nome = escolher("--file-selection", "--title=Escolha o instalador Windows", FILTRO)
        if not nome:
            return
        arquivo = Path(nome)
    arquivo = arquivo.absolute()
    if args.empacotar:
        validar(arquivo)
        nome = escolher("--file-selection", "--save", "--confirm-overwrite", "--title=Salvar pacote Debian",
                        f"--filename={arquivo.with_suffix('.deb')}")
        if nome:
            empacotar(arquivo, Path(nome))
            subprocess.run(["zenity", "--info", "--no-markup", "--title=Pacote Debian criado",
                            "--text", f"{nome}\n\nApós instalar o .deb, abra Iniciar → Programas Windows → Instaladores empacotados."])
    else:
        validar(arquivo)
        executar_flatpak("bottles", arquivo)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as erro:
        subprocess.run(["zenity", "--error", "--no-markup", "--title=Programas Windows", "--text", str(erro)])
        raise SystemExit(1)
