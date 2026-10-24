"""Lazy Azure clients shared by every module. Nothing here connects at import time."""

from __future__ import annotations

from functools import lru_cache

from azure.cosmos import ContainerProxy, CosmosClient
from azure.storage.blob import BlobServiceClient, ContainerClient
from openai import OpenAI

from machines.config import get_settings


@lru_cache
def openai_client() -> OpenAI:
    settings = get_settings()
    settings.require("azure_openai_api_key")
    return OpenAI(
        api_key=settings.azure_openai_api_key.get_secret_value(),
        base_url=settings.openai_base_url,
    )


@lru_cache
def cosmos_container(name: str) -> ContainerProxy:
    settings = get_settings()
    settings.require("cosmos_endpoint", "cosmos_key")
    client = CosmosClient(
        settings.cosmos_endpoint, credential=settings.cosmos_key.get_secret_value()
    )
    return client.get_database_client(settings.cosmos_database).get_container_client(name)


@lru_cache
def blob_container() -> ContainerClient:
    settings = get_settings()
    settings.require("blob_connection_string")
    return BlobServiceClient.from_connection_string(
        settings.blob_connection_string.get_secret_value()
    ).get_container_client(settings.blob_cvs_container)
