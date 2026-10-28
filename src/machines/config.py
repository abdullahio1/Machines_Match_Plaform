"""Typed application settings, loaded from environment variables and `.env.local`."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Later files win. `.env` kept so existing local setups keep working; both are git-ignored.
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Azure Key Vault (optional) ---
    # Set = the secrets below (SecretStr fields) are read from the vault, as azure-openai-api-key etc.
    key_vault_url: str | None = Field(None, description="https://<vault>.vault.azure.net/")

    # --- Azure AI Foundry (OpenAI-compatible v1 endpoint) ---
    azure_openai_endpoint: str | None = Field(
        None, description="https://<resource>.openai.azure.com"
    )
    azure_openai_api_key: SecretStr | None = None
    chat_deployment: str = "gpt-5.4"
    # Reasoning model for compare_candidates() only; unset = chat_deployment
    compare_deployment: str | None = None
    embedding_deployment: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536

    # --- Cosmos DB for NoSQL ---
    cosmos_endpoint: str | None = None
    cosmos_key: SecretStr | None = None
    cosmos_database: str = "Machines_db"
    cosmos_ads_container: str = "ads"
    cosmos_cvs_container: str = "cvs"

    # --- Azure Blob Storage (original CV PDFs, only with the candidate's opt-in, M2-9) ---
    blob_connection_string: SecretStr | None = None
    blob_cvs_container: str = "cvs"

    # --- Databricks SQL warehouse (Gold CVs, read once by etl/load_cvs.py) ---
    dbck_server_hostname: str | None = None
    dbck_http_path: str | None = None
    dbck_access_token: SecretStr | None = None
    dbck_gold_table: str = "cv_match.gold.candidate_documents"

    # --- JobTech APIs ---
    jobsearch_base_url: str = "https://jobsearch.api.jobtechdev.se"
    taxonomy_base_url: str = (
        "https://taxonomy.api.jobtechdev.se/v1/taxonomy"  # possibly unnessesary
    )

    # --- Retrieval / matching knobs ---
    max_ads_per_query: int = 100  # JobSearch hard limit per page is 100
    max_pages_per_query: int = 2  # => at most 200 ads fetched per occupation query
    min_similarity: float = 0.38  # calibrated on 5 test CVs in M2-7

    # Accept the endpoint with or without the "/openai/v1" suffix the portal sometimes shows.
    @field_validator("azure_openai_endpoint")
    @classmethod
    def _strip_openai_suffix(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.rstrip("/").removesuffix("/openai/v1")

    @property
    def openai_base_url(self) -> str:
        """Base URL for the OpenAI SDK against Azure's OpenAI-compatible v1 API."""
        self.require("azure_openai_endpoint")
        return f"{self.azure_openai_endpoint}/openai/v1/"

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # The vault URL itself comes from the environment or .env.local
        url = env_settings().get("key_vault_url") or dotenv_settings().get("key_vault_url")
        if not url:
            return init_settings, env_settings, dotenv_settings, file_secret_settings
        # Imported here, so settings without a vault don't load the Azure SDK
        from azure.identity import DefaultAzureCredential
        from pydantic_settings import AzureKeyVaultSettingsSource

        vault = AzureKeyVaultSettingsSource(
            settings_cls, url, DefaultAzureCredential(), dash_to_underscore=True
        )
        # The vault beats .env.local, so a rotated key wins over a stale local copy
        return init_settings, env_settings, vault, dotenv_settings, file_secret_settings

    ## Raise error for missing values
    def require(self, *names: str) -> None:
        missing = [n.upper() for n in names if not getattr(self, n)]
        if missing:
            raise RuntimeError(
                f"Missing settings {missing} — fill them in .env.local or Key Vault"
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
