"""KEY_VAULT_URL switches the secrets from .env.local to Azure Key Vault (M4-6)."""

import azure.identity
import pydantic_settings
from pydantic_settings import PydanticBaseSettingsSource

from machines.config import Settings


class FakeVault(PydanticBaseSettingsSource):
    """Stands in for AzureKeyVaultSettingsSource, so no network or login is needed."""

    urls = []

    def __init__(self, settings_cls, url, credential, dash_to_underscore):
        super().__init__(settings_cls)
        FakeVault.urls.append(url)

    def get_field_value(self, field, field_name):
        return None, field_name, False

    def __call__(self):
        return {"cosmos_key": "from-vault"}


def _settings(monkeypatch, tmp_path, env_local: str) -> Settings:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("KEY_VAULT_URL", raising=False)
    monkeypatch.delenv("COSMOS_KEY", raising=False)
    monkeypatch.setattr(pydantic_settings, "AzureKeyVaultSettingsSource", FakeVault)
    monkeypatch.setattr(azure.identity, "DefaultAzureCredential", lambda: None)
    FakeVault.urls.clear()
    (tmp_path / ".env.local").write_text(env_local)
    return Settings()


def test_without_vault_url_secrets_come_from_env_local(monkeypatch, tmp_path):
    settings = _settings(monkeypatch, tmp_path, "COSMOS_KEY=local\n")
    assert settings.cosmos_key.get_secret_value() == "local"
    assert FakeVault.urls == []


def test_vault_wins_over_env_local(monkeypatch, tmp_path):
    settings = _settings(
        monkeypatch,
        tmp_path,
        "KEY_VAULT_URL=https://demo.vault.azure.net/\nCOSMOS_KEY=stale\n",
    )
    assert settings.cosmos_key.get_secret_value() == "from-vault"
    assert FakeVault.urls == ["https://demo.vault.azure.net/"]
