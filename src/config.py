"""Application configuration via Pydantic Settings."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
	"""Runtime settings loaded from environment variables."""

	model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

	app_env: str = Field(default="development", alias="APP_ENV")
	log_level: str = Field(default="INFO", alias="LOG_LEVEL")

	qdrant_host: str = Field(default="localhost", alias="QDRANT_HOST")
	qdrant_port: int = Field(default=6333, alias="QDRANT_PORT")
	qdrant_collection_prefix: str = Field(default="docsense_", alias="QDRANT_COLLECTION_PREFIX")

	embedding_model: str = Field(default="BAAI/bge-m3", alias="EMBEDDING_MODEL")
	embedding_batch_size: int = Field(default=32, alias="EMBEDDING_BATCH_SIZE")

	chunking_strategy: str = Field(default="structure_first", alias="CHUNKING_STRATEGY")
	chunk_min_tokens: int = Field(default=100, alias="CHUNK_MIN_TOKENS")
	chunk_soft_target_tokens: int = Field(default=500, alias="CHUNK_SOFT_TARGET_TOKENS")
	chunk_hard_max_tokens: int = Field(default=1500, alias="CHUNK_HARD_MAX_TOKENS")
	chunk_overlap_tokens: int = Field(default=25, alias="CHUNK_OVERLAP_TOKENS")

	api_host: str = "0.0.0.0"
	api_port: int = 8000

	data_dir: Path = Path(".data")
	default_top_k: int = 20

	@property
	def sources_registry_file(self) -> Path:
		"""Path to persistent source registry json file."""
		return self.data_dir / "sources.json"

	def collection_name(self, source_id: str) -> str:
		"""Return Qdrant collection name for a source."""
		return f"{self.qdrant_collection_prefix}{source_id}"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
	"""Get shared singleton settings."""
	settings = Settings()
	settings.data_dir.mkdir(parents=True, exist_ok=True)
	return settings
