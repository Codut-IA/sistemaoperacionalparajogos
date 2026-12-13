import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

LINUX = Path(__file__).resolve().parents[1] / "linux"
sys.path.insert(0, str(LINUX))
import atualizar
import aplicativos


class Atualizacao(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.estado = self.root / "estado"
        self.preparo = self.estado / "pendente"
        self.repo = self.root / "repo"
        linux = self.repo / "linux"
        linux.mkdir(parents=True)
        (linux / "pacotes.txt").write_text("steam-installer\n")
        (linux / "instalar.sh").write_text('#!/bin/sh\nprintf "%s" "$1" > "$RESULTADO"\nexit "$RETORNO"\n')
        self.saida = self.root / "resultado"
        self.enterContext(patch.dict(os.environ, RESULTADO=str(self.saida), RETORNO="0"))
        self.enterContext(patch.object(atualizar, "ESTADO", self.estado))
        self.enterContext(patch.object(atualizar, "ATIVO", linux))
        self.enterContext(patch.object(atualizar, "URL", self.repo.as_uri()))
        atualizar.git("init", "-q", "-b", "main", str(self.repo))
        atualizar.git("-C", str(self.repo), "add", ".")
        atualizar.git("-C", str(self.repo), "-c", "user.email=teste@example.org", "-c", "user.name=Teste",
                      "commit", "-qm", "teste")
        self.rev = atualizar.git("-C", str(self.repo), "rev-parse", "HEAD")

    def verificar(self, **campos):
        run = dict(head_sha=self.rev, head_branch="main", event="push", conclusion="success")
        run.update(campos)
        resposta = io.BytesIO(json.dumps({"workflow_runs": [run]}).encode())
        with patch("urllib.request.urlopen", return_value=resposta):
            atualizar.atualizar("preparar")

    def test_validacao_pino_e_aplicacao_offline(self):
        for campos in [dict(head_sha="f" * 40), dict(event="pull_request"),
                       dict(conclusion="failure"), dict(head_branch="teste")]:
            self.verificar(**campos)
            self.assertFalse(self.preparo.exists())
        self.verificar()
        self.assertTrue(self.preparo.is_dir())
        self.assertFalse(self.saida.exists())
        with patch("urllib.request.urlopen", side_effect=AssertionError):
            atualizar.atualizar("preparar")
            atualizar.atualizar("aplicar")
            atualizar.atualizar("preparar")
        self.assertEqual(self.saida.read_text(), "--somente-kit")
        self.assertEqual(atualizar.ler(self.estado / "revisao"), self.rev)
        self.assertFalse(self.preparo.exists())

    def test_erro_de_instalacao_e_adulteracao(self):
        self.verificar()
        with patch.dict(os.environ, RETORNO="1"), self.assertRaises(subprocess.CalledProcessError):
            atualizar.atualizar("aplicar")
        self.assertFalse((self.estado / "revisao").exists())
        self.assertTrue(self.preparo.is_dir())
        (self.preparo / "src/linux/instalar.sh").write_text("exit 0\n")
        with self.assertRaises(ValueError):
            atualizar.atualizar("aplicar")
        self.assertFalse((self.estado / "revisao").exists())

        self.verificar()
        atualizar.atualizar("aplicar")
        self.assertEqual(atualizar.ler(self.estado / "revisao"), self.rev)

    def test_manual_substitui_pendente_e_nunca_regride(self):
        self.verificar()
        atualizar.atualizar(None)
        self.assertEqual(self.saida.read_text(), "")
        self.assertFalse(self.preparo.exists())
        self.assertEqual(atualizar.ler(self.estado / "revisao"), self.rev)


class InstalacaoFlatpak(unittest.TestCase):
    def test_download_com_retentativa_e_atualizacao(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            flatpak = pasta / "flatpak"
            flatpak.write_text("""#!/bin/sh
echo "$*" >> "$TESTE/chamadas"
case "$1" in
    info) test -f "$TESTE/instalado" ;;
    install)
        if [ ! -f "$TESTE/falhou" ]; then
            touch "$TESTE/falhou"
            exit 1
        fi
        touch "$TESTE/instalado" ;;
    update) test -f "$TESTE/instalado" ;;
esac
""")
            flatpak.chmod(0o755)
            (pasta / "sleep").write_text("#!/bin/sh\nexit 0\n")
            (pasta / "sleep").chmod(0o755)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], TESTE=tmp,
                       XDG_STATE_HOME=tmp, CODUT_RESULTADO=str(pasta / "fim"))
            cmd = ["bash", LINUX / "flatpak-instalar.sh", "org.vinegarhq.Sober"]
            for _ in range(2):
                subprocess.run(cmd, check=True, env=env, capture_output=True, timeout=10)
                self.assertEqual((pasta / "fim").read_text().strip(), "ok")
                (pasta / "fim").unlink()
            linhas = (pasta / "chamadas").read_text().splitlines()
            self.assertEqual(sum(l.startswith("install ") for l in linhas), 2)
            self.assertIn("update --user -y org.vinegarhq.Sober", linhas)
            self.assertEqual(subprocess.run([*cmd[:2], "invalido"], env=env).returncode, 2)

    def test_terminal_sem_confirmacao_nao_indica_sucesso(self):
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0)), \
                self.assertRaisesRegex(RuntimeError, "flatpak-org.vinegarhq.Sober.log"):
            aplicativos.instalar_flatpak("roblox")

    def test_automatico_limita_se_a_apps_instalados_e_uma_vez_por_dia(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            (pasta / "pgrep").write_text("#!/bin/sh\nexit 1\n")
            (pasta / "pgrep").chmod(0o755)
            (pasta / "flatpak").write_text("""#!/bin/sh
echo "$*" >> "$TESTE/chamadas"
if [ "$1" = info ]; then test "$3" = org.vinegarhq.Sober; fi
""")
            (pasta / "flatpak").chmod(0o755)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], TESTE=tmp, XDG_STATE_HOME=tmp)
            for _ in range(2):
                subprocess.run(["sh", LINUX / "atualizar-apps.sh"], env=env, check=True, timeout=5)
            self.assertEqual((pasta / "chamadas").read_text().splitlines(), [
                "info --user org.vinegarhq.Sober", "update --user --noninteractive -y org.vinegarhq.Sober",
                "info --user com.usebottles.bottles"])
