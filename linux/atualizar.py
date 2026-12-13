"""Atualização manual ou em duas etapas pelo systemd. O chamador mantém o flock."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

REPO = "Codut-IA/sistemaoperacionalparajogos"
URL = f"https://github.com/{REPO}.git"
ESTADO = Path("/var/lib/codut-jogos")
ATIVO = Path("/usr/local/lib/codut-jogos")


def git(*args):
    return subprocess.check_output(["git", *args], text=True, timeout=120).strip()


def ler(caminho):
    try:
        return caminho.read_text().strip()
    except FileNotFoundError:
        return ""


def aprovada(rev):
    import json
    import urllib.request

    url = (f"https://api.github.com/repos/{REPO}/actions/workflows/desktop.yml/runs"
           f"?branch=main&event=push&status=success&head_sha={rev}&per_page=1")
    req = urllib.request.Request(url, headers={"User-Agent": "Codut-Jogos"})
    with urllib.request.urlopen(req, timeout=20) as resposta:
        dados = json.load(resposta)
    return any(r["head_sha"] == rev and r["head_branch"] == "main" and r["event"] == "push"
               and r["conclusion"] == "success" for r in dados["workflow_runs"])


def instalar(pasta, rev, automatico):
    args = ["/bin/sh", str(pasta / "linux/instalar.sh")]
    if automatico:
        args.append("--somente-kit")
    subprocess.run(args, check=True)
    nova = ESTADO / "revisao.nova"
    nova.write_text(rev + "\n")
    nova.replace(ESTADO / "revisao")
    print(f"Atualização concluída: {rev}. O desktop será carregado na próxima sessão.")


def copia_integra(pasta, rev):
    if not (pasta / "linux/instalar.sh").is_file():
        return False
    try:
        return (git("-C", str(pasta), "rev-parse", "HEAD") == rev
                and not git("-C", str(pasta), "status", "--porcelain"))
    except subprocess.CalledProcessError:
        return False


def atualizar(modo):
    ESTADO.mkdir(parents=True, exist_ok=True)
    pendente = ESTADO / "pendente"
    instalada = ler(ESTADO / "revisao")
    pronta = ler(pendente / "revisao")
    if modo == "aplicar":
        if not pronta:
            return
        if pronta != instalada and ler(pendente / "anterior") == instalada:
            pasta = pendente / "src"
            if not copia_integra(pasta, pronta):
                raise ValueError("A cópia pendente mudou. Execute o atualizador manual.")
            instalar(pasta, pronta, True)
        shutil.rmtree(pendente)
        return

    print("Consultando a versão no GitHub…", flush=True)
    rev, ref = git("ls-remote", "--exit-code", URL, "refs/heads/main").split()
    if ref != "refs/heads/main" or len(rev) != 40 or not all(c in "0123456789abcdef" for c in rev):
        raise ValueError("Revisão inválida para a branch main.")
    if rev == instalada:
        if pendente.exists():
            shutil.rmtree(pendente)
        print(f"O sistema já usa a revisão {rev}.")
        return
    automatico = modo == "preparar"
    if (automatico and pronta == rev and ler(pendente / "anterior") == instalada
            and copia_integra(pendente / "src", pronta)):
        print("Atualização já preparada.")
        return
    if automatico and not aprovada(rev):
        print("Aguardando validação da versão pelo GitHub.")
        return
    import tempfile

    with tempfile.TemporaryDirectory(dir=ESTADO) as tmp:
        pasta = Path(tmp) / "src"
        git("clone", "--quiet", "--depth=1", "--single-branch", "--branch", "main", URL, str(pasta))
        if git("-C", str(pasta), "rev-parse", "HEAD") != rev:
            raise ValueError("A versão mudou durante o download. Tente novamente.")
        if automatico:
            if (pasta / "linux/pacotes.txt").read_bytes() != (ATIVO / "pacotes.txt").read_bytes():
                raise ValueError("Novas dependências. Use Iniciar → Atualizar pelo GitHub.")
            (Path(tmp) / "anterior").write_text(instalada)
            (Path(tmp) / "revisao").write_text(rev)
            if pendente.exists():
                shutil.rmtree(pendente)
            Path(tmp).rename(pendente)
            print(f"Revisão {rev} pronta para a próxima inicialização.")
        else:
            instalar(pasta, rev, False)
            if pendente.exists():
                shutil.rmtree(pendente)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    opcoes = parser.add_mutually_exclusive_group()
    opcoes.add_argument("--preparar", dest="modo", action="store_const", const="preparar")
    opcoes.add_argument("--aplicar", dest="modo", action="store_const", const="aplicar")
    try:
        atualizar(parser.parse_args().modo)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as erro:
        sys.exit(f"Atualização não concluída: {erro}")
