"""Central configuration. Everything is local and environment-driven."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Ollama --------------------------------------------------------------
    forgeai_model: str = Field(default="qwen3.5:4b", alias="FORGEAI_MODEL")
    forgeai_base_url: str = Field(default="http://localhost:11434", alias="FORGEAI_BASE_URL")
    forgeai_timeout: float = Field(default=180.0, alias="FORGEAI_TIMEOUT_SECONDS")
    forgeai_temperature: float = Field(default=0.1, alias="FORGEAI_TEMPERATURE")
    forgeai_max_retries: int = Field(default=2, alias="FORGEAI_MAX_RETRIES")
    forgeai_num_ctx: int = Field(default=4096, alias="FORGEAI_NUM_CTX")
    forgeai_seed: int = Field(default=17, alias="FORGEAI_SEED")

    # Assignment constraints ---------------------------------------------
    forgeai_max_iterations: int = Field(default=3, alias="FORGEAI_MAX_ITERATIONS")
    forgeai_max_questions: int = Field(default=5, alias="FORGEAI_MAX_QUESTIONS")
    forgeai_min_evals: int = Field(default=20, alias="FORGEAI_MIN_EVALS")
    forgeai_target_score: float = Field(default=0.85, alias="FORGEAI_TARGET_SCORE")

    # Retrieval / ingestion ----------------------------------------------
    forgeai_chunk_chars: int = Field(default=1100, alias="FORGEAI_CHUNK_CHARS")
    forgeai_chunk_overlap: int = Field(default=150, alias="FORGEAI_CHUNK_OVERLAP")
    forgeai_top_k: int = Field(default=5, alias="FORGEAI_TOP_K")
    forgeai_threshold: float = Field(default=0.03, alias="FORGEAI_RETRIEVAL_THRESHOLD")

    # Judge / generation --------------------------------------------------
    forgeai_judge_weight: float = Field(default=0.35, alias="FORGEAI_JUDGE_WEIGHT")
    forgeai_eval_batch: int = Field(default=4, alias="FORGEAI_EVAL_BATCH")
    forgeai_judge_batch: int = Field(default=4, alias="FORGEAI_JUDGE_BATCH")
    forgeai_log_prompts: bool = Field(default=True, alias="FORGEAI_LOG_PROMPTS")

    forgeai_runs_dir: str = Field(default=str(PROJECT_ROOT / "runs"), alias="FORGEAI_RUNS_DIR")

    @field_validator("forgeai_max_iterations")
    @classmethod
    def _cap_iterations(cls, value: int) -> int:
        return max(0, min(3, value))

    @field_validator("forgeai_max_questions")
    @classmethod
    def _cap_questions(cls, value: int) -> int:
        return max(0, min(5, value))

    @field_validator("forgeai_min_evals")
    @classmethod
    def _min_evals(cls, value: int) -> int:
        return max(20, value)

    @field_validator("forgeai_judge_weight")
    @classmethod
    def _judge_weight(cls, value: float) -> float:
        return max(0.0, min(0.6, value))

    @field_validator("forgeai_chunk_overlap")
    @classmethod
    def _overlap(cls, value: int) -> int:
        return max(0, value)

    @property
    def runs_dir(self) -> Path:
        return Path(self.forgeai_runs_dir)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def reload_settings() -> Settings:
    get_settings.cache_clear()
    return get_settings()


def ensure_directories(settings: Settings | None = None) -> None:
    s = settings or get_settings()
    s.runs_dir.mkdir(parents=True, exist_ok=True)
