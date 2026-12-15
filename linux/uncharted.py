#!/usr/bin/python3
import os
from pathlib import Path
import subprocess

from vincular import JOGO, MONTAGEM, encontrou

BASE = Path("/usr/local/lib/codut-jogos")
ORIGEM = MONTAGEM / JOGO
LOCAL = Path.home() / "Jogos" / "Uncharted"
FONTE = "https://api.github.com/repos/spacepepperoni/uncharted_Linux/releases/latest"
NOME = "Uncharted-x86_64.AppImage"


def executar_auxiliar(nome):
    p = subprocess.run(["sudo", "-n", str(BASE / nome)], text=True, capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.strip() or "O sistema não conseguiu concluir a operação.")


def preparar_jogo():
    try:
        disponivel = os.path.ismount(MONTAGEM) and encontrou(ORIGEM)
    except OSError:
        disponivel = False
    if not disponivel:
        executar_auxiliar("vincular.py")
    espelho = LOCAL / "Game"
    espelho.mkdir(parents=True, exist_ok=True)
    # O launcher pode criar Saves dentro desta pasta Linux. Somente o conteúdo do disco é ligado.
    for nome in ("eboot.bin", "big2-ps4_Shipping.elf", "big3-ps4_Shipping.elf", "sce_discmap.plt",
                 "sce_module", "sce_sys", "shareddata", "u1data", "u2data", "u3data"):
        fonte, link = ORIGEM / nome, espelho / nome
        if not os.path.lexists(link) and fonte.exists():
            link.symlink_to(fonte, target_is_directory=fonte.is_dir())
    app = LOCAL / NOME
    if not app.is_file():
        import hashlib
        import json
        import tempfile
        import urllib.request

        cabecalho = {"User-Agent": "Codut-Jogos", "Accept": "application/vnd.github+json"}
        with urllib.request.urlopen(urllib.request.Request(FONTE, headers=cabecalho), timeout=35) as resposta:
            release = json.load(resposta)
        asset = next((a for a in release.get("assets", []) if a.get("name") == NOME), None)
        if not asset:
            raise ValueError("A versão atual do port não publicou o AppImage com o nome esperado.")
        url = asset["browser_download_url"]
        if not url.startswith("https://github.com/spacepepperoni/uncharted_Linux/releases/download/"):
            raise ValueError("Endereço do arquivo diferente do repositório esperado.")
        digest = asset.get("digest")
        resumo = hashlib.sha256() if digest else None
        with tempfile.NamedTemporaryFile(dir=LOCAL, delete=False) as tmp:
            caminho = Path(tmp.name)
        try:
            with urllib.request.urlopen(url, timeout=90) as resposta, caminho.open("wb") as saida:
                buffer = bytearray(256 * 1024)
                vista = memoryview(buffer)
                while tamanho := resposta.readinto(buffer):
                    bloco = vista[:tamanho]
                    saida.write(bloco)
                    if resumo is not None:
                        resumo.update(bloco)
            if caminho.stat().st_size != asset["size"]:
                raise ValueError("Download incompleto. Abra Uncharted para tentar novamente.")
            with caminho.open("rb") as arquivo:
                if arquivo.read(4) != b"\x7fELF":
                    raise ValueError("O arquivo recebido não é um executável Linux.")
            if resumo is not None and "sha256:" + resumo.hexdigest() != digest:
                raise ValueError("O download não confere com o resumo publicado pelo projeto.")
            caminho.chmod(0o755)
            caminho.replace(app)
        finally:
            caminho.unlink(missing_ok=True)
    return app, espelho


def abrir_jogo():
    import fcntl

    LOCAL.mkdir(parents=True, exist_ok=True)
    # O descritor fecha no exec. A trava cobre a preparação e o diálogo inicial.
    diretorio = os.open(LOCAL, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        try:
            fcntl.flock(diretorio, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        app, pasta = preparar_jogo()
        aviso = LOCAL / ".pasta-indicada"
        if not aviso.exists():
            subprocess.run(["zenity", "--info", "--no-markup", "--title=Uncharted",
                            "--text", f"Na aba Game, selecione a pasta abaixo. Depois escolha a campanha.\n\n{pasta}"])
            aviso.touch()
        os.chdir(LOCAL)
        os.environ["BB_GAME_DIR"] = str(pasta)
        os.execl(str(app), str(app))
    finally:
        os.close(diretorio)
