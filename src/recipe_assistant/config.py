"""Projenin tek ayar modülü: dosya yolları ve veritabanı bağlantı ayarları.

`.env` yalnızca burada okunur (python-dotenv). Diğer modüller ve scriptler yolları ve
bağlantı ayarlarını buradan alır; kodda sabit adres/yol tutulmaz.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")  # mevcut ortam değişkenlerini ezmez

DATA_DIR = ROOT / "data"
RAW_CSV = DATA_DIR / "raw" / "datav2.csv"
PROCESSED_JSONL = DATA_DIR / "processed" / "recipes.jsonl"
DICTIONARY_CSV = DATA_DIR / "dictionary" / "ingredients.csv"
EVAL_DIR = DATA_DIR / "eval"
REPORTS_DIR = ROOT / "reports"
MIGRATIONS_DIR = ROOT / "db" / "migrations"
MODELS_DIR = ROOT / "models"  # indirilen embedding modelleri (git dışı)

DEFAULT_EMBEDDING_MODEL = "BAAI/bge-m3"  # Faz 2 kıyası: test MRR@10 0,884 (e5-large 0,764); bkz. reports/embedding_eval.md
EMBEDDING_CANDIDATES = ("BAAI/bge-m3", "intfloat/multilingual-e5-large", "intfloat/multilingual-e5-base")
EMBEDDING_MAX_TOKENS = 512  # model girdisi bu uzunlukta kırpılır (bge-m3 varsayılanı 8192: gereksiz yavaş)


# Hibrit getirici: v1 ayar bölümünde seçilen ağırlık ve güven eşiği (reports/retrieval_eval.md, commit c00fde1).
HYBRID_WEIGHTS = {"coverage": 0.5, "used": 2.0, "missing": 1.0, "cos": 0.5, "keyword": 0.0, "title": 2.0}
HYBRID_THRESHOLD = 0.7138


def api_settings() -> dict[str, float]:
    """Yerel web demosu ayarları (.env): oturum ömrü (sn), en fazla oturum, LLM çağrısında toplam bekleme üst sınırı (sn)."""
    return {"session_ttl_s": float(os.environ.get("API_SESSION_TTL_S", "1800")),
            "max_sessions": float(os.environ.get("API_MAX_SESSIONS", "100")),
            "llm_max_wait_s": float(os.environ.get("API_LLM_MAX_WAIT_S", "20"))}


def db_pool_settings() -> tuple[int, int]:
    """Web API veritabanı bağlantı havuzu boyutu (.env: DB_POOL_MIN, DB_POOL_MAX); 1 <= min <= max olmalı."""
    lo, hi = int(os.environ.get("DB_POOL_MIN", "1")), int(os.environ.get("DB_POOL_MAX", "4"))
    if not 1 <= lo <= hi:
        raise ValueError(f"DB_POOL_MIN ({lo}) ile DB_POOL_MAX ({hi}) için 1 <= min <= max olmalı")
    return lo, hi


def embedding_model() -> str:
    """Kullanılacak embedding modelinin kimliği: EMBEDDING_MODEL ortam değişkeni ya da varsayılan."""
    return os.environ.get("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)


# --- LLM (Faz 3) ---
# Sağlayıcılar OpenAI uyumlu sohbet uç noktası sunar; anahtarlar yalnızca ortamdan okunur ve hiçbir yerde yazdırılmaz.
LLM_PROVIDERS = {
    "groq": {"base_url": "https://api.groq.com/openai/v1", "key_env": "GROQ_API_KEY",
             "default_model": "qwen/qwen3.8-27b", "rpm": 30, "tpm": 8000},  # ücretsiz plan; model: reports/llm_model_selection.md
    "mistral": {"base_url": "https://api.mistral.ai/v1", "key_env": "MISTRAL_API_KEY",
                "default_model": "mistral-small-latest", "rpm": 60, "tpm": 50000},  # ücretsiz planda API kapalı (402)
    "ollama": {"base_url": "http://127.0.0.1:11434/v1", "key_env": "", "default_model": "", "rpm": 0, "tpm": 0},
}
DEFAULT_LLM_PROVIDER = "groq"
LLM_TIMEOUT_S = 30.0
LLM_MAX_RETRIES = 4
# LLM'e giden yapılış metninin karakter sınırı: ilk (anlatılan) tarif ve diğerleri. 1.500 karakterde tariflerin %78'i tam
# gider. shortcut: Groq ücretsiz plan 8K token/dk ile sınırlı; plan büyürse ikisi eşitlenir.
LLM_LEAD_STEPS_CHARS = 4000
LLM_STEPS_CHARS = 1500
# Bir çağrıda modelin yazabileceği en çok token. Sağlayıcının dakikalık sınırından peşin düşülür: büyüdükçe sonraki
# soru bekler. Ölçülen en uzun yanıt 748, 25 malzemeli mesajın analizi 379 token; aşan yanıt cümle sonunda biter, aşan analiz kural ayrıştırıcısına düşer.
LLM_ANSWER_MAX_TOKENS = int(os.environ.get("LLM_ANSWER_MAX_TOKENS", "900"))
LLM_ANALYSIS_MAX_TOKENS = int(os.environ.get("LLM_ANALYSIS_MAX_TOKENS", "500"))


def llm_provider() -> str:
    """Seçili LLM sağlayıcısı: LLM_PROVIDER (groq | mistral | ollama) ya da varsayılan."""
    name = os.environ.get("LLM_PROVIDER", DEFAULT_LLM_PROVIDER).strip().lower()
    if name not in LLM_PROVIDERS:
        raise RuntimeError(f"Bilinmeyen LLM_PROVIDER: {name} (geçerli: {', '.join(LLM_PROVIDERS)})")
    return name


def llm_model(provider: str | None = None) -> str:
    """Sohbet modeli: LLM_MODEL ortam değişkeni ya da sağlayıcının varsayılanı."""
    return os.environ.get("LLM_MODEL") or LLM_PROVIDERS[provider or llm_provider()]["default_model"]


def llm_api_key(provider: str | None = None) -> str:
    """Sağlayıcının API anahtarı (yalnızca .env/ortamdan). Değer yazdırılmamalı; tanımlı değilse RuntimeError."""
    env = LLM_PROVIDERS[provider or llm_provider()]["key_env"]
    key = os.environ.get(env, "").strip() if env else ""
    if env and not key:
        raise RuntimeError(f"{env} tanımlı değil: .env dosyasına ekleyin.")
    return key


@dataclass(frozen=True)
class DbSettings:
    """PostgreSQL bağlantı ayarları. Şifre repr/log çıktısına girmez."""

    host: str
    port: int
    user: str
    dbname: str
    password: str = field(repr=False)


def db_settings(dbname: str | None = None) -> DbSettings:
    """Ortamdan (.env) veritabanı ayarlarını okur.

    Varsayılanlar yalnızca yerel geliştirme içindir (127.0.0.1:5432). Şifrenin varsayılanı yoktur;
    tanımlı değilse RuntimeError fırlatılır. `dbname` verilirse POSTGRES_DB yerine kullanılır.
    """
    password = os.environ.get("POSTGRES_PASSWORD")
    if not password:
        raise RuntimeError("POSTGRES_PASSWORD tanımlı değil: .env.example'ı .env olarak kopyalayıp şifre girin.")
    return DbSettings(
        host=os.environ.get("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        user=os.environ.get("POSTGRES_USER", "recipe"),
        dbname=dbname or os.environ.get("POSTGRES_DB", "recipes"),
        password=password,
    )
