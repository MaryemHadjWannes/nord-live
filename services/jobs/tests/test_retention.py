import pytest
from app import main, retention


class FakeCursor:
    def __init__(self, rowcount):
        self.rowcount = rowcount
        self.executed = []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params):
        self.executed.append((sql, params))


class FakeConn:
    def __init__(self, rowcount=3):
        self.cur = FakeCursor(rowcount)
        self.committed = False

    def cursor(self):
        return self.cur

    def commit(self):
        self.committed = True


def test_run_supprime_et_valide():
    conn = FakeConn(rowcount=7)
    assert retention.run(conn, days=10) == 7
    assert conn.cur.executed == [(retention.PURGE_SQL, (10,))]
    assert conn.committed


def test_run_refuse_une_duree_invalide():
    with pytest.raises(ValueError):
        retention.run(FakeConn(), days=0)


def test_main_tache_inconnue(capsys):
    assert main.main(["x", "inconnue"]) == 2
    assert "usage" in capsys.readouterr().err
