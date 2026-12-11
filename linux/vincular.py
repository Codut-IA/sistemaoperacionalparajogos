#!/usr/bin/python3 -I
"""Localiza o volume pelo conteúdo e monta somente para leitura em um caminho fixo."""
import os
from pathlib import Path
import subprocess
import sys

MONTAGEM = Path("/mnt/codut-windows")
JOGO = Path("Program Files (x86)/DODI-Repacks/Uncharted The Nathan Drake Collection/Game")
ARQUIVOS = ("eboot.bin", "big2-ps4_Shipping.elf", "big3-ps4_Shipping.elf")


def encontrou(pasta):
    return all((pasta / nome).is_file() for nome in ARQUIVOS)


def montar(dispositivo, destino, opcoes, *, check=True):
    return subprocess.run(["/usr/bin/mount", "-t", "ntfs-3g", "-o", opcoes, dispositivo, str(destino)],
                          check=check, capture_output=True, text=True)


def main():
    import json
    import pwd
    from tempfile import mkdtemp

    usuario = pwd.getpwuid(1000)
    opcoes = f"ro,norecover,nosuid,nodev,noexec,uid={usuario.pw_uid},gid={usuario.pw_gid},umask=0077"
    MONTAGEM.mkdir(mode=0o755, exist_ok=True)
    if os.path.ismount(MONTAGEM):
        if encontrou(MONTAGEM / JOGO):
            return
        raise ValueError("O ponto de montagem está ocupado e não contém esta coleção.")
    dados = json.loads(subprocess.check_output(
        ["/usr/bin/lsblk", "--json", "--list", "--paths", "--output", "PATH,FSTYPE,TYPE"], text=True))
    candidatos = []
    for item in dados["blockdevices"]:
        if item.get("fstype") != "ntfs" or item.get("type") != "part":
            continue
        tmp = Path(mkdtemp(prefix="codut-", dir="/run"))
        try:
            if montar(item["path"], tmp, opcoes, check=False).returncode:
                continue
            try:
                if encontrou(Path(tmp) / JOGO):
                    candidatos.append(item["path"])
            finally:
                subprocess.run(["/usr/bin/umount", tmp], check=True)
        finally:
            if not os.path.ismount(tmp):
                tmp.rmdir()
    if len(candidatos) != 1:
        raise ValueError("Não identifiquei uma única partição NTFS legível com a pasta Game desta instalação. Confira o caminho e o estado do BitLocker no Windows.")
    montar(candidatos[0], MONTAGEM, opcoes)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as erro:
        sys.exit(str(erro))
