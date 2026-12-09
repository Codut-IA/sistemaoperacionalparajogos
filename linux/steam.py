#!/usr/bin/python3
"""Inicialização nativa e diagnóstico, executados apenas quando solicitados."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

STATE = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "codut-jogos"
LOG = STATE / "steam.log"
PACOTES = ("steam-installer", "steam-libs:amd64", "steam-libs-i386:i386",
           "libgl1-mesa-dri:i386", "libvulkan1:i386", "mesa-vulkan-drivers:i386")


def comando(modo):
    exe = "/usr/games/steam" if os.access("/usr/games/steam", os.X_OK) else shutil.which("steam")
    if not exe:
        raise RuntimeError("Cliente nativo ausente. Use Atualizar pelo GitHub ou Steam alternativa (Flatpak) no menu Iniciar.")
    return [exe, "-gamepadui"] if modo == "bigpicture" else [exe]


def diagnostico():
    linhas = []
    for args in (["dpkg", "--print-foreign-architectures"],
                 ["dpkg-query", "-W", "-f", "${binary:Package} ${db:Status-Status} ${Version}\\n", *PACOTES],
                 ["xdpyinfo"], ["glxinfo", "-B"], ["busctl", "--user", "--no-pager", "status", "org.freedesktop.DBus"]):
        try:
            r = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=12)
            texto = (r.stdout + r.stderr).strip()
            if args[0] == "xdpyinfo" and r.returncode == 0:
                texto = next((s.strip() for s in texto.splitlines() if "dimensions:" in s), "X11 disponível")
            linhas.append(f"{args[0]} (código {r.returncode})\n{texto[:3200]}")
        except (OSError, subprocess.TimeoutExpired) as erro:
            linhas.append(str(erro))
    if LOG.exists():
        with LOG.open("rb") as arquivo:
            arquivo.seek(max(0, LOG.stat().st_size - 8000))
            linhas.append(f"{LOG}\n" + arquivo.read().decode(errors="replace"))
    return "\n\n".join(linhas)


def lancar(modo):
    if not os.environ.get("DISPLAY"):
        raise RuntimeError("Abra a Steam na sessão gráfica do Codut Jogos.")
    cmd = comando(modo)
    STATE.mkdir(parents=True, exist_ok=True)
    if LOG.is_file() and LOG.stat().st_size > 2 * 1024 * 1024:
        LOG.replace(LOG.with_suffix(".anterior.log"))
    with LOG.open("a", encoding="utf-8") as arquivo:
        print(time.strftime("\n[%Y-%m-%d %H:%M:%S]"), *cmd, file=arquivo, flush=True)
        p = subprocess.run(cmd, stdout=arquivo, stderr=subprocess.STDOUT)
    if p.returncode:
        raise RuntimeError(f"A Steam encerrou com código {p.returncode}. Consulte Diagnóstico da Steam no menu Iniciar.\n\n{LOG}")
    # A Steam pode entregar o pedido a um cliente existente e retornar com sucesso.
    if subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "steam"], stdout=subprocess.DEVNULL).returncode:
        # Uma saída normal após horas de jogo não é falha de inicialização.
        return False
    return True


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "steam"
    try:
        if modo == "diagnostico":
            subprocess.run(["zenity", "--text-info", "--title=Diagnóstico da Steam", "--width=820", "--height=550"],
                           input=diagnostico(), text=True)
        else:
            inicio = time.monotonic()
            if not lancar(modo) and time.monotonic() - inicio < 12:
                raise RuntimeError("A Steam terminou antes de abrir uma janela. Consulte Diagnóstico da Steam ou abra Steam alternativa (Flatpak) pelo menu Iniciar.")
    except (OSError, RuntimeError, subprocess.SubprocessError) as erro:
        print(erro, file=sys.stderr)
        if os.environ.get("DISPLAY"):
            subprocess.run(["zenity", "--error", "--no-markup", "--title=Steam", "--text", str(erro)])
        sys.exit(1)
