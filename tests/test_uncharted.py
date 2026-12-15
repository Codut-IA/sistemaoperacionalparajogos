import hashlib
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
import uncharted
import vincular


@unittest.skipIf(os.name == "nt", "Exercita links simbólicos do desktop Linux")
class PreparacaoUncharted(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.origem = Path(tmp.name) / "origem"
        self.origem.mkdir()
        self.local = Path(tmp.name) / "local"
        self.espelho = self.local / "Game"
        self.app = self.local / uncharted.NOME
        self.enterContext(patch.object(uncharted, "MONTAGEM", Path(tmp.name)))
        self.enterContext(patch.object(uncharted, "ORIGEM", self.origem))
        self.enterContext(patch.object(uncharted, "LOCAL", self.local))
        self.montar = self.enterContext(patch.object(uncharted, "executar_auxiliar"))

    def download(self, dados, tamanho, digest=None):
        url = "https://github.com/spacepepperoni/uncharted_Linux/releases/download/teste/jogo"
        asset = {"name": uncharted.NOME, "browser_download_url": url, "size": tamanho}
        if digest is not None:
            asset["digest"] = digest
        return patch("urllib.request.urlopen", side_effect=[
            io.BytesIO(json.dumps({"assets": [asset]}).encode()), io.BytesIO(dados)])

    def test_primeira_abertura_baixa_e_verifica_appimage(self):
        (self.origem / "eboot.bin").touch()
        dados = b"\x7fELF" + bytes(range(256)) * 1025
        digest = "sha256:" + hashlib.sha256(dados).hexdigest()
        with self.download(dados, len(dados), digest) as abrir:
            self.assertEqual(uncharted.preparar_jogo(), (self.app, self.espelho))
        self.assertEqual(abrir.call_count, 2)
        self.assertEqual(self.app.read_bytes(), dados)
        self.assertEqual((self.espelho / "eboot.bin").resolve(), self.origem / "eboot.bin")
        self.montar.assert_called_once_with("vincular.py")

    def test_download_sem_digest_dispensa_hash(self):
        dados = b"\x7fELFteste"
        with self.download(dados, len(dados)), patch("hashlib.sha256", side_effect=AssertionError):
            uncharted.preparar_jogo()
        self.assertEqual(self.app.read_bytes(), dados)
        self.assertTrue(os.access(self.app, os.X_OK))

    def test_download_invalido_descarta_temporario(self):
        for dados, tamanho, digest, erro in [
            (b"\x7fELF", 10, None, "incompleto"),
            (b"HTML", 4, None, "executável Linux"),
            (b"\x7fELF", 4, "sha256:" + "0" * 64, "resumo publicado"),
        ]:
            with self.subTest(erro=erro), self.download(dados, tamanho, digest), self.assertRaisesRegex(ValueError, erro):
                uncharted.preparar_jogo()
            self.assertEqual(list(self.local.iterdir()), [self.espelho])

    def test_reabertura_recupera_so_links_ausentes(self):
        self.espelho.mkdir(parents=True)
        self.app.touch()
        (self.espelho / "eboot.bin").write_bytes(b"local")
        (self.origem / "u1data").mkdir()
        (self.origem / "u2data").mkdir()
        (self.espelho / "u2data").symlink_to(self.origem / "u2data", target_is_directory=True)
        (self.espelho / "shareddata").symlink_to(self.origem / "ausente", target_is_directory=True)
        stat_original = os.stat
        ja_vinculados = {str(self.origem / nome) for nome in ("eboot.bin", "u2data", "shareddata")}

        def verificar_stat(caminho, *args, **kwargs):
            self.assertNotIn(str(caminho), ja_vinculados)
            return stat_original(caminho, *args, **kwargs)

        with patch("urllib.request.urlopen", side_effect=AssertionError("download inesperado")), \
                patch("os.stat", verificar_stat):
            self.assertEqual(uncharted.preparar_jogo(), (self.app, self.espelho))
        self.assertEqual((self.espelho / "eboot.bin").read_bytes(), b"local")
        self.assertEqual((self.espelho / "u1data").readlink(), self.origem / "u1data")
        self.assertEqual((self.espelho / "u2data").readlink(), self.origem / "u2data")
        self.assertEqual((self.espelho / "shareddata").readlink(), self.origem / "ausente")
        self.assertFalse((self.espelho / "u3data").exists())
        self.montar.assert_called_once_with("vincular.py")

    def test_volume_montado_exige_os_tres_arquivos(self):
        self.local.mkdir()
        self.app.touch()
        for nome in vincular.ARQUIVOS:
            (self.origem / nome).touch()
        with patch.object(os.path, "ismount", return_value=True) as montado:
            self.assertEqual(uncharted.preparar_jogo(), (self.app, self.espelho))
            montado.assert_called_once_with(uncharted.MONTAGEM)
            self.montar.assert_not_called()
            for nome in vincular.ARQUIVOS:
                with self.subTest(nome=nome):
                    marcador = self.origem / nome
                    marcador.unlink()
                    self.montar.reset_mock()
                    uncharted.preparar_jogo()
                    self.montar.assert_called_once_with("vincular.py")
                    marcador.touch()
        with patch.object(os.path, "ismount", return_value=False):
            self.montar.reset_mock()
            uncharted.preparar_jogo()
            self.montar.assert_called_once_with("vincular.py")

    def test_falha_de_acesso_preserva_erro_do_auxiliar(self):
        self.montar.side_effect = RuntimeError("volume indisponível")
        with patch.object(os.path, "ismount", return_value=True), \
                patch.object(uncharted, "encontrou", side_effect=PermissionError), \
                self.assertRaisesRegex(RuntimeError, "volume indisponível"):
            uncharted.preparar_jogo()
        self.montar.assert_called_once_with("vincular.py")
        self.assertFalse(self.local.exists())

    def test_atalho_concorrente_falha_e_entrega_ao_cliente(self):
        import fcntl

        self.local.mkdir()
        self.app.write_text('#!/bin/sh\n[ "$BB_GAME_DIR" = "$PWD/Game" ] && flock -n . touch iniciou\n')
        self.app.chmod(0o755)
        (self.local / ".pasta-indicada").touch()
        codigo = """
import aplicativos, uncharted, sys
from pathlib import Path
uncharted.LOCAL = Path(sys.argv[1])
uncharted.ORIGEM = uncharted.LOCAL / "origem"
uncharted.executar_auxiliar = lambda nome: None
aplicativos.iniciar("uncharted")
"""
        comando = [sys.executable, "-c", codigo, self.local]
        diretorio = os.open(self.local, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(diretorio, fcntl.LOCK_EX)
            subprocess.run(comando, cwd=LINUX, check=True, timeout=5)
            self.assertFalse(self.espelho.exists())
            self.assertFalse((self.local / "iniciou").exists())
        finally:
            os.close(diretorio)
        self.montar.side_effect = RuntimeError("volume indisponível")
        with self.assertRaisesRegex(RuntimeError, "volume indisponível"):
            uncharted.abrir_jogo()
        # O cliente real deste teste tenta adquirir a mesma trava depois do exec.
        subprocess.run(comando, cwd=LINUX, check=True, timeout=5)
        self.assertTrue((self.local / "iniciou").exists())
