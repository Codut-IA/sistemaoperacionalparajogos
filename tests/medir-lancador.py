"""Linux: python3 tests/medir-lancador.py ../checkout-anterior ."""
import argparse
import os
from pathlib import Path
import resource
import select
import statistics
import subprocess
import sys
import tempfile


def memoria(pasta, ambiente, pronto):
    # Só o binário do cliente é trocado. O lançador real aguarda o cliente pelo stdin.
    codigo = """
import steam
steam.comando = lambda modo: ['sh', '-c', 'echo pronto > "$PRONTO"; read -r tecla']
steam.lancar('steam')
"""
    fd = os.open(pronto, os.O_RDWR | os.O_NONBLOCK)
    try:
        with subprocess.Popen([sys.executable, "-c", codigo], cwd=pasta, stdin=subprocess.PIPE,
                              env=ambiente, stderr=subprocess.DEVNULL) as proc:
            try:
                if not select.select([fd], [], [], 10)[0]:
                    raise RuntimeError("O cliente de teste não iniciou.")
                os.read(fd, 64)
                dados = Path(f"/proc/{proc.pid}/smaps_rollup").read_text()
                memoria_kib = {l.split(":")[0]: int(l.split()[1]) for l in dados.splitlines() if l.startswith(("Rss:", "Pss:"))}
            finally:
                proc.communicate(input=b"fim\n", timeout=5)
            if proc.returncode:
                raise RuntimeError(f"Erro no lançador: {proc.returncode}")
            return memoria_kib["Rss"], memoria_kib["Pss"]
    finally:
        os.close(fd)


def cpu_arquivos(pasta, ambiente):
    antes = resource.getrusage(resource.RUSAGE_CHILDREN)
    subprocess.run([sys.executable, "aplicativos.py", "arquivos"], cwd=pasta, env=ambiente, check=True)
    depois = resource.getrusage(resource.RUSAGE_CHILDREN)
    return 1000 * ((depois.ru_utime - antes.ru_utime) + (depois.ru_stime - antes.ru_stime))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkouts", type=Path, nargs="+")
    parser.add_argument("--amostras", type=int, default=21)
    args = parser.parse_args()
    pastas = [p.resolve() / "linux" for p in args.checkouts]
    medidas = {p: [] for p in pastas}
    with tempfile.TemporaryDirectory() as tmp:
        pronto = Path(tmp) / "pronto"
        os.mkfifo(pronto)
        for nome in ("pcmanfm", "pgrep"):
            fake = Path(tmp) / nome
            fake.write_text("#!/bin/sh\nexit 0\n")
            fake.chmod(0o755)
        env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], DISPLAY=":teste",
                   XDG_STATE_HOME=tmp, PRONTO=str(pronto))
        for i in range(args.amostras + 1):
            for p in (pastas if i % 2 == 0 else reversed(pastas)):
                amostra = (*memoria(p, env, pronto), cpu_arquivos(p, env))
                if i:
                    medidas[p].append(amostra)
    for p, valores in medidas.items():
        rss, pss, cpu = map(statistics.median, zip(*valores))
        print(f"{p.parent}: mediana de {len(valores)} | RSS {rss:.0f} KiB | PSS {pss:.0f} KiB | CPU atalho Arquivos {cpu:.2f} ms")


if __name__ == "__main__":
    main()
