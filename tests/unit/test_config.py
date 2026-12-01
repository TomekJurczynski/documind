from pathlib import Path

import pytest
from pydantic import ValidationError

from documind.config import Settings, get_settings

ENV_EXAMPLE = Path(__file__).parents[2] / ".env.example"


def env_example() -> dict[str, str]:
    lines = ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines if line and not line.startswith("#"))


def test_reads_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-secret")
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@db:5432/other")
    monkeypatch.setenv("INGEST_CONCURRENCY", "9")
    monkeypatch.setenv("LOG_JSON", "false")

    settings = get_settings()

    assert settings.anthropic_api_key.get_secret_value() == "sk-ant-secret"
    assert settings.database_url == "postgresql+asyncpg://u:p@db:5432/other"
    assert settings.ingest_concurrency == 9
    assert settings.log_json is False
    assert "sk-ant-secret" not in repr(settings)


def test_fields_match_env_example() -> None:
    assert {name.upper() for name in Settings.model_fields} == set(env_example())


def test_defaults_match_env_example(monkeypatch: pytest.MonkeyPatch) -> None:
    defaults = Settings()
    for name, value in env_example().items():
        monkeypatch.setenv(name, value)

    assert Settings().model_dump(exclude={"anthropic_api_key"}) == defaults.model_dump(
        exclude={"anthropic_api_key"}
    )


@pytest.mark.parametrize("name", ["LOCAL_CLASSIFIER_THRESHOLD", "NOT_FOUND_THRESHOLD"])
@pytest.mark.parametrize("value", ["-0.1", "1.1"])
def test_rejects_threshold_outside_0_1(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        Settings()


def test_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY")

    with pytest.raises(ValidationError):
        Settings()
