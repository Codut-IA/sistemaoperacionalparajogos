#!/usr/bin/python3
"""Entradas da área de trabalho e do menu. Sem serviço residente."""
import os
from pathlib import Path
import subprocess
import sys

BASE = Path(__file__).resolve().parent
BIN = "/usr/local/lib/codut-jogos/aplicativos.py"
TERMINAL = ("xterm", "-bg", "#141622", "-fg", "#edf0f8", "-cr", "#a8eadc")
APPS = {
    "arquivos": ("Arquivos", "system-file-manager"),
    "steam": ("Steam", "steam"),
    "uncharted": ("Uncharted", "applications-games"),
    "spotify": ("Spotify", "spotify-client"),
    "discord": ("Discord", "discord"),
    "roblox": ("Roblox", "roblox"),
}
FLATPAKS = {"spotify": "com.spotify.Client", "discord": "com.discordapp.Discord",
            "roblox": "org.vinegarhq.Sober", "steam-alternativa": "com.valvesoftware.Steam",
            "chrome": "com.google.Chrome", "bottles": "com.usebottles.bottles"}
NOMES = {**{k: v[0] for k, v in APPS.items()}, "steam-alternativa": "Steam (Flatpak)",
         "chrome": "Google Chrome", "bottles": "Programas Windows (Bottles)"}


def pergunta(titulo, mensagem):
    return subprocess.run(["zenity", "--question", "--title", titulo, "--text", mensagem,
                           "--no-markup", "--default-cancel"]).returncode == 0


def instalar_flatpak(chave):
    from tempfile import TemporaryDirectory

    app = FLATPAKS[chave]

    # O código de saída do xterm nem sempre acompanha o do instalador.
    with TemporaryDirectory() as tmp:
        resultado = Path(tmp) / "concluido"
        subprocess.run([*TERMINAL, "-T", NOMES[chave], "-e", str(BASE / "flatpak-instalar.sh"), app],
                       env=dict(os.environ, CODUT_RESULTADO=str(resultado)))
        if resultado.is_file():
            return
    estado = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state")
    log = estado / "codut-jogos" / f"flatpak-{app}.log"
    raise RuntimeError(f"Não foi possível preparar {NOMES[chave]}. Consulte {log}.")


def executar_flatpak(chave, arquivo=None, anexos=()):
    app = FLATPAKS[chave]
    if subprocess.run(["flatpak", "info", app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        mensagem = f"Instalar {NOMES[chave]} pelo Flathub nesta conta? O primeiro download pode incluir um ambiente de execução compartilhado."
        if chave == "roblox":
            mensagem += " O Sober abrirá o instalador do Roblox. Escolha a instalação automática."
        if chave == "bottles":
            mensagem += " Na primeira abertura, conclua a configuração e crie um ambiente do tipo Aplicativo. Depois selecione o instalador novamente."
        if not pergunta(NOMES[chave], mensagem):
            return
        instalar_flatpak(chave)
    if chave == "roblox":
        os.execl("/bin/sh", "sh", str(BASE / "roblox.sh"))
    if anexos:
        # Manter os arquivos vizinhos no mesmo caminho, apenas para esta execução.
        acessos = [f"--filesystem={item}:ro" for item in (arquivo, *anexos)]
        os.execlp("flatpak", "flatpak", "run", *acessos, app, "-e", str(arquivo))
    elif arquivo is not None:
        os.execlp("flatpak", "flatpak", "run", "--file-forwarding", app, "-e", "@@", str(arquivo), "@@")
    else:
        os.execlp("flatpak", "flatpak", "run", app)


def instalar_entradas(destino, base_ativa=None):
    destino.mkdir(parents=True, exist_ok=True)
    base_ativa = base_ativa or BASE
    icones = base_ativa / "icons"
    atalhos = {}
    for chave, (nome, tema) in APPS.items():
        desenho = icones / (chave + ".svg")
        icone = str(desenho) if (BASE / "icons" / desenho.name).is_file() else tema
        entrada = destino / f"codut-{chave}.desktop"
        entrada.write_text(f"[Desktop Entry]\nType=Application\nName={nome}\nIcon={icone}\nExec={BIN} {chave}\nTerminal=false\nCategories=Utility;\n", encoding="utf-8")
        entrada.chmod(0o755)
        atalhos[chave] = f"{nome},{BIN} {chave},{icone}"
    windows = base_ativa / "windows.py"
    (destino / "codut-windows.desktop").write_text(
        f"[Desktop Entry]\nType=Application\nName=Codut Windows\nExec={windows} %f\n"
        f"Icon={icones}/windows.svg\nTerminal=false\nCategories=Utility;\n"
        "MimeType=application/x-msdownload;application/vnd.microsoft.portable-executable;"
        "application/x-dosexec;application/x-ms-dos-executable;application/x-msi;\n",
        encoding="utf-8")
    linhas = [
        "^sep(JOGOS)",
        atalhos["steam"], atalhos["uncharted"], atalhos["roblox"],
        f"Abrir jogo…,{BIN} abrir-jogo,{icones}/jogar.svg",
        "^sep(ÁREA DE TRABALHO)",
        atalhos["arquivos"],
        f"Aplicativos,^checkout(aplicativos),{icones}/apps.svg",
        f"Opções da Steam,^checkout(steam),{icones}/steam.svg",
        f"Programas Windows,^checkout(windows),{icones}/windows.svg",
        "^sep()",
        f"Atualizar pelo GitHub,{BIN} atualizar,{icones}/atualizar.svg",
        f"Voltar ao Windows,{BIN} voltar,{icones}/voltar.svg",
        "^tag(aplicativos)",
        atalhos["spotify"], atalhos["discord"],
        f"Google Chrome,{BIN} chrome,{icones}/navegador.svg",
        f"Atualizar Roblox (Sober),{BIN} roblox-atualizar,{icones}/atualizar.svg",
        "^tag(steam)",
        f"Abrir Big Picture,{BIN} bigpicture,{icones}/jogar.svg",
        f"Steam alternativa (Flatpak),{BIN} steam-alternativa,{icones}/steam.svg",
        f"Diagnóstico da Steam,{BIN} diagnostico,{icones}/diagnostico.svg",
        "^tag(windows)",
        f"Bottles,{BIN} bottles,{icones}/bottles.svg",
        f"Abrir EXE ou MSI…,{windows},{icones}/windows.svg",
        f"Criar pacote Debian…,{windows} --empacotar,{icones}/pacote.svg",
        f"Instaladores empacotados…,{windows} --instalados,{icones}/arquivos.svg",
    ]
    (BASE / "menu.csv").write_text("\n".join(linhas) + "\n", encoding="utf-8")


def iniciar(chave):
    if chave == "chrome" and os.access("/usr/bin/google-chrome-stable", os.X_OK):
        os.execl("/usr/bin/google-chrome-stable", "google-chrome-stable")
    if chave == "roblox-atualizar":
        instalar_flatpak("roblox")
        subprocess.run(["zenity", "--info", "--title=Roblox", "--text=Sober pronto. Abra Roblox pelo menu Iniciar."])
    elif chave in FLATPAKS:
        executar_flatpak(chave)
    elif chave in ("steam", "bigpicture", "diagnostico"):
        from steam import main as abrir_steam
        abrir_steam(chave)
    elif chave == "arquivos":
        os.execlp("pcmanfm", "pcmanfm", "--profile=codut", str(Path.home()))
    elif chave == "abrir-jogo":
        escolha = subprocess.run(["zenity", "--file-selection", "--title=Escolha um jogo Linux, EXE, MSI ou atalho .desktop"], capture_output=True, text=True)
        if escolha.returncode:
            return
        jogo = Path(escolha.stdout.rstrip("\n")).resolve(strict=True)
        if not jogo.is_file():
            raise ValueError("Selecione um arquivo de jogo.")
        if jogo.suffix.lower() in (".exe", ".msi"):
            os.execl(str(BASE / "windows.py"), "windows.py", str(jogo))
        if jogo.suffix.lower() == ".desktop":
            os.execlp("gio", "gio", "launch", str(jogo))
        with jogo.open("rb") as arquivo:
            if arquivo.read(4) != b"\x7fELF":
                raise ValueError("Selecione um executável Linux, AppImage ou atalho .desktop. Para jogos Windows, adicione o executável à biblioteca Steam e selecione o Proton nas propriedades de compatibilidade.")
        if not os.access(jogo, os.X_OK):
            if not pergunta("Abrir jogo", f"Permitir a execução de {jogo.name} nesta conta?"):
                return
            jogo.chmod(jogo.stat().st_mode | 0o100)
        os.chdir(jogo.parent)
        os.execl(str(jogo), str(jogo))
    elif chave == "atualizar":
        os.execlp(TERMINAL[0], *TERMINAL, "-T", "Atualização do Codut Jogos", "-e", str(BASE / "atualizar-terminal.sh"))
    elif chave == "voltar":
        if pergunta("Voltar ao Windows", "Reiniciar no Windows agora? Salve a partida antes de confirmar."):
            from uncharted import executar_auxiliar
            executar_auxiliar("voltar.py")
    elif chave == "uncharted":
        from uncharted import LOCAL, preparar_jogo
        # Executado em processo separado. O desktop continua respondendo durante o download.
        app, pasta = preparar_jogo()
        aviso = LOCAL / ".pasta-indicada"
        if not aviso.exists():
            subprocess.run(["zenity", "--info", "--no-markup", "--title=Uncharted",
                            "--text", f"Na aba Game, selecione a pasta abaixo. Depois escolha a campanha.\n\n{pasta}"])
            aviso.touch()
        os.chdir(LOCAL)
        os.environ["BB_GAME_DIR"] = str(pasta)
        os.execl(str(app), str(app))


def ler_acao(argumentos):
    acoes = (*APPS, "roblox-atualizar", "abrir-jogo", "bigpicture", "diagnostico",
             "steam-alternativa", "chrome", "bottles", "atualizar", "voltar", "instalar-entradas")
    if len(argumentos) == 1 and argumentos[0] in acoes:
        return argumentos[0]

    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("acao", choices=acoes)
    return parser.parse_args(argumentos).acao


if __name__ == "__main__":
    acao = ler_acao(sys.argv[1:])
    try:
        if acao == "instalar-entradas":
            if BASE == Path(BIN).parent:
                instalar_entradas(Path("/usr/local/share/applications"))
            else:
                instalar_entradas(BASE / "entradas", Path(BIN).parent)
        else:
            iniciar(acao)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as erro:
        subprocess.run(["zenity", "--error", "--no-markup", "--title=Codut Jogos", "--text", str(erro)])
        sys.exit(1)
