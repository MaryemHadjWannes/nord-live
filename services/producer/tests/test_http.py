from app import sources
from app.http import RETRY_STATUSES, build_session


def test_session_retries_transient_errors():
    session = build_session(retries=4, backoff=0.5)
    retry = session.get_adapter("https://example.org").max_retries
    assert retry.total == 4
    assert retry.backoff_factor == 0.5
    assert set(RETRY_STATUSES) <= set(retry.status_forcelist)
    assert set(retry.allowed_methods) == {"GET"}


def test_session_has_user_agent():
    assert "nord-live" in build_session(1, 0).headers["User-Agent"]


def test_config_reads_http_settings(monkeypatch):
    monkeypatch.setenv("HTTP_TIMEOUT", "5")
    monkeypatch.setenv("HTTP_RETRIES", "2")
    monkeypatch.setenv("HTTP_BACKOFF", "0.25")
    cfg = sources.Config.from_env()
    assert (cfg.http_timeout, cfg.http_retries, cfg.http_backoff) == (5.0, 2, 0.25)


def test_config_http_defaults(monkeypatch):
    for k in ("HTTP_TIMEOUT", "HTTP_RETRIES", "HTTP_BACKOFF"):
        monkeypatch.delenv(k, raising=False)
    cfg = sources.Config.from_env()
    assert (cfg.http_timeout, cfg.http_retries, cfg.http_backoff) == (20.0, 3, 1.0)
