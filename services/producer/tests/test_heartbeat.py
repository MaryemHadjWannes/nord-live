import os
import time

from app.heartbeat import beat


def test_beat_cree_et_rafraichit_le_fichier(tmp_path):
    f = tmp_path / "hb"
    beat(str(f))
    assert f.exists()
    os.utime(f, (0, 0))
    beat(str(f))
    assert time.time() - f.stat().st_mtime < 5


def test_beat_ignore_une_erreur_disque():
    beat("/proc/inexistant/hb")  # ne doit pas lever
