#!/usr/bin/python3
"""Abrir instaladores Windows na conta de jogos ou distribuí-los em um .deb do Codut."""
import argparse
import os
from pathlib import Path
import re
import subprocess

from aplicativos import executar_flatpak

PACOTES = Path("/usr/share/codut-windows")
CONJUNTOS = Path("/opt/codut-windows")
COMPLEMENTOS = {".cab", ".bin"}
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
    tipo = arquivo.suffix.lower()
    if not arquivo.is_file() or tipo not in TIPOS:
        raise ValueError("Escolha um arquivo .exe ou .msi.")
    with arquivo.open("rb") as entrada:
        cabecalho = entrada.read(512)
        if not cabecalho.startswith(TIPOS[tipo]):
            raise ValueError(f"O conteúdo não corresponde à extensão {tipo}.")
        if tipo == ".msi":
            if len(cabecalho) < 512 or cabecalho[28:30] != b"\xfe\xff":
                raise ValueError("O cabeçalho do MSI está incompleto ou inválido.")
            return
        posicao = int.from_bytes(cabecalho[60:64], "little")
        entrada.seek(posicao)
        pe = entrada.read(26)
        if posicao < 64 or len(pe) < 26 or pe[:4] != b"PE\0\0":
            raise ValueError("Executável PE inválido ou incompleto. Confira o download.")
        if pe[4:6] not in (b"\x4c\x01", b"\x64\x86"):
            raise ValueError("Este ambiente aceita executáveis Windows x86 e x64.")


def validar_anexos(arquivo, anexos):
    nomes = set()
    for item in anexos:
        if (item.parent != arquivo.parent or item.is_symlink() or not item.is_file()
                or item.suffix.lower() not in COMPLEMENTOS or not item.name.isprintable()):
            raise ValueError("Selecione apenas arquivos CAB ou BIN regulares da pasta do instalador.")
        nome = item.name.casefold()
        if nome in nomes:
            raise ValueError("Há arquivos auxiliares com nomes repetidos no Windows.")
        nomes.add(nome)


def escolher_anexos(arquivo):
    opcoes = []
    with os.scandir(arquivo.parent) as entradas:
        for entrada in entradas:
            nome, _, extensao = entrada.name.rpartition(".")
            if nome and f".{extensao.lower()}" in COMPLEMENTOS and entrada.is_file(follow_symlinks=False):
                opcoes.append(Path(entrada.path))
    if not opcoes:
        return []
    opcoes.sort()
    linhas = []
    for indice, item in enumerate(opcoes):
        linhas.extend(["FALSE", str(indice), item.name])
    resposta = escolher("--list", "--checklist", "--width=540", "--height=360",
                        "--title=Arquivos auxiliares", "--text=Marque os arquivos do instalador ou continue sem marcar.",
                        "--column=Incluir", "--column=ID", "--column=Arquivo", "--hide-column=2",
                        "--print-column=2", "--separator=,", "--", *linhas)
    if resposta is None:
        return None
    selecionados = []
    for indice in resposta.split(","):
        if indice:
            if not indice.isdecimal() or int(indice) >= len(opcoes):
                raise ValueError("Seleção de arquivos inválida. Tente novamente.")
            selecionados.append(opcoes[int(indice)])
    return selecionados


def empacotar(arquivo, destino, anexos=()):
    import hashlib
    import tempfile
    import unicodedata

    validar(arquivo)
    validar_anexos(arquivo, anexos)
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
        copia.mkdir()
        resumo = hashlib.sha256()
        for item in (arquivo, *sorted(anexos)):
            with item.open("rb") as entrada, (copia / item.name).open("wb") as saida:
                if anexos:
                    resumo.update(os.fsencode(item.name) + b"\0")
                    resumo.update(os.fstat(entrada.fileno()).st_size.to_bytes(8, "little"))
                while bloco := entrada.read(1024 * 1024):
                    resumo.update(bloco)
                    saida.write(bloco)
        pacote = f"codut-win-{slug}-{resumo.hexdigest()[:16]}"
        # /usr é reservado pelo Flatpak. O conjunto precisa de caminhos vizinhos.
        base = CONJUNTOS if anexos else PACOTES
        dados = raiz / base.relative_to("/") / pacote
        dados.parent.mkdir(parents=True)
        copia.rename(dados)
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


def arquivos_do_pacote(pacote):
    if not re.fullmatch(r"codut-win-[a-z0-9-]+-[a-f0-9]{16}", pacote):
        raise ValueError("Identificador de pacote inválido.")
    pastas = [p / pacote for p in (PACOTES, CONJUNTOS) if (p / pacote).is_dir()]
    if len(pastas) != 1 or pastas[0].is_symlink():
        raise ValueError("Pacote ausente ou ambíguo. Reinstale o arquivo .deb.")
    itens = sorted(pastas[0].iterdir())
    instaladores = [p for p in itens if p.suffix.lower() in TIPOS]
    if len(instaladores) != 1 or instaladores[0].is_symlink():
        raise ValueError("Pacote incompleto. Reinstale o arquivo .deb.")
    arquivo = instaladores[0]
    validar(arquivo)
    anexos = [p for p in itens if p != arquivo]
    validar_anexos(arquivo, anexos)
    return arquivo, anexos


def instalador_do_pacote(pacote):
    return arquivos_do_pacote(pacote)[0]


def escolher_instalado():
    linhas = []
    ignorados = 0
    for pasta in sorted([*PACOTES.glob("codut-win-*"), *CONJUNTOS.glob("codut-win-*")]):
        try:
            arquivo = instalador_do_pacote(pasta.name)
        except (OSError, ValueError):
            ignorados += 1
            continue
        linhas.extend([pasta.name, arquivo.name])
    if ignorados:
        subprocess.run(["zenity", "--warning", f"--text=Pacotes inválidos ignorados: {ignorados}. Reinstale os .deb afetados."])
    if not linhas:
        if not ignorados:
            subprocess.run(["zenity", "--info", "--text=Nenhum instalador empacotado instalado pelo Debian."])
        return None
    return escolher("--list", "--title=Instaladores empacotados", "--column=Pacote", "--column=Arquivo",
                    "--hide-column=1", "--print-column=1", "--", *linhas)


def abrir(arquivo, anexos):
    if not anexos:
        executar_flatpak("bottles", arquivo)
        return
    validar_anexos(arquivo, anexos)
    if any(":" in str(item) or item.is_symlink() for item in (arquivo, *anexos)):
        raise ValueError("Use arquivos locais sem links simbólicos ou dois-pontos no caminho.")
    if arquivo.resolve().parts[1] in {"usr", "app", "etc", "dev", "proc", "sys", "bin", "sbin", "lib", "lib64"}:
        raise ValueError("Copie o conjunto para uma pasta em sua conta antes de abri-lo.")
    executar_flatpak("bottles", arquivo, anexos)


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
    if pacote:
        abrir(*arquivos_do_pacote(pacote))
        return
    arquivo = args.arquivo
    if arquivo is None:
        nome = escolher("--file-selection", "--title=Escolha o instalador Windows", FILTRO)
        if not nome:
            return
        arquivo = Path(nome)
    arquivo = arquivo.absolute()
    validar(arquivo)
    anexos = escolher_anexos(arquivo)
    if anexos is None:
        return
    if args.empacotar:
        nome = escolher("--file-selection", "--save", "--confirm-overwrite", "--title=Salvar pacote Debian",
                        f"--filename={arquivo.with_suffix('.deb')}")
        if nome:
            empacotar(arquivo, Path(nome), anexos)
            subprocess.run(["zenity", "--info", "--no-markup", "--title=Pacote Debian criado",
                            "--text", f"{nome}\n\nApós instalar o .deb, abra Iniciar → Programas Windows → Instaladores empacotados."])
    else:
        abrir(arquivo, anexos)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as erro:
        subprocess.run(["zenity", "--error", "--no-markup", "--title=Programas Windows", "--text", str(erro)])
        raise SystemExit(1)
