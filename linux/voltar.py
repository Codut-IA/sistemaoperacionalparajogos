#!/usr/bin/python3 -I
import re
import subprocess
import sys

EFI = "/usr/bin/efibootmgr"


def entrada_windows(listagem):
    caminho = re.compile(r"(?:File\(|/)\\EFI\\Microsoft\\Boot\\bootmgfw\.efi(?=\)|\s|$|57494e44|WINDOWS)", re.I)
    entradas = [item.group(1) for linha in listagem.splitlines()
                if (item := re.match(r"^Boot([0-9A-Fa-f]{4})\*\s+", linha))
                and caminho.search(linha)]
    if len(entradas) != 1:
        raise ValueError("Não encontrei uma única entrada UEFI ativa do Windows. Use o menu de boot do PC e escolha Windows Boot Manager.")
    return entradas[0].upper()


def main():
    entrada = entrada_windows(subprocess.check_output([EFI, "-v"], text=True))
    subprocess.run([EFI, "-n", entrada], check=True)
    estado = subprocess.check_output([EFI], text=True)
    if not re.search(rf"^BootNext:\s*{entrada}\s*$", estado, re.I | re.M):
        raise ValueError("O firmware não confirmou a próxima inicialização. Use o menu de boot do PC.")
    subprocess.run(["/usr/bin/systemctl", "reboot"], check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as erro:
        sys.exit(str(erro))
