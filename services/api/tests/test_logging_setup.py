import json
import logging

from app import logging_setup


def _record(msg="bonjour", exc_info=None):
    return logging.LogRecord("t", logging.WARNING, __file__, 1, msg, None, exc_info)


def test_json_formatter_fields():
    logging_setup.SERVICE = "demo"
    out = json.loads(logging_setup.JsonFormatter().format(_record()))
    assert out["level"] == "WARNING"
    assert out["service"] == "demo"
    assert out["message"] == "bonjour"
    assert out["ts"].endswith("+00:00")


def test_json_formatter_includes_exception():
    try:
        raise ValueError("boom")
    except ValueError:
        import sys

        out = json.loads(logging_setup.JsonFormatter().format(_record("x", sys.exc_info())))
    assert "ValueError: boom" in out["exc"]


def test_setup_uses_json_by_default(monkeypatch):
    monkeypatch.delenv("LOG_FORMAT", raising=False)
    logging_setup.setup_logging("demo")
    assert isinstance(logging.getLogger().handlers[0].formatter, logging_setup.JsonFormatter)


def test_setup_text_format(monkeypatch):
    monkeypatch.setenv("LOG_FORMAT", "text")
    logging_setup.setup_logging("demo")
    assert not isinstance(logging.getLogger().handlers[0].formatter, logging_setup.JsonFormatter)
