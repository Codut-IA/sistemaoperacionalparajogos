import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

LINUX = Path(__file__).resolve().parents[1] / "linux"
sys.path.insert(0, str(LINUX))
import uncharted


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
        self.enterContext(patch.object(uncharted, "ORIGEM", self.origem))
        self.enterContext(patch.object(uncharted, "LOCAL", self.local))
        self.montar = self.enterContext(patch.object(uncharted, "executar_auxiliar"))

    def test_primeira_abertura_baixa_e_verifica_appimage(self):
        (self.origem / "eboot.bin").touch()
        dados = b"\x7fELFteste"
        url = "https://github.com/spacepepperoni/uncharted_Linux/releases/download/teste/jogo"
        asset = {"name": uncharted.NOME, "browser_download_url": url, "size": len(dados),
                 "digest": "sha256:" + hashlib.sha256(dados).hexdigest()}
        respostas = [io.BytesIO(json.dumps({"assets": [asset]}).encode()), io.BytesIO(dados)]
        with patch("urllib.request.urlopen", side_effect=respostas) as abrir:
            self.assertEqual(uncharted.preparar_jogo(), (self.app, self.espelho))
        self.assertEqual(abrir.call_count, 2)
        self.assertEqual(self.app.read_bytes(), dados)
        self.assertEqual((self.espelho / "eboot.bin").resolve(), self.origem / "eboot.bin")
        self.montar.assert_called_once_with("vincular.py")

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
