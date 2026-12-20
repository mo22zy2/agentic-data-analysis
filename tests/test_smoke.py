from fastapi import FastAPI

from agent.main import app


def test_app_is_fastapi_app() -> None:
    assert isinstance(app, FastAPI)
