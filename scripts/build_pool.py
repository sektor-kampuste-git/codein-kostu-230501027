r"""Değerlendirme havuzunu birleştirir ve kaynağa göre katmanlı, rastgele ikiye böler (yöntem: docs/havuz_bolme.md).

  $env:PYTHONPATH="src;scripts"; .venv\Scripts\python.exe scripts\build_pool.py

Girdi: data/eval/pool_raw/{gemini,copilot,chatgpt}.txt (her satır bir soru; çok turlu sorular ' → ' ile ayrılır),
her birinin SHA-256'sı yanındaki .sha256 dosyasıyla doğrulanır. Çıktı: pool_v1.jsonl (120), pool_dev.jsonl ve
pool_test.jsonl (kaynak başına yarı yarıya) ve her birinin .sha256 dosyası. Tohum, sonuçlara bakmadan pool_v1.jsonl'in
SHA-256'sının ilk 8 hex karakterinden türetilir. Betik test yarısının içeriğini yazdırmaz.
"""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

from recipe_assistant.config import EVAL_DIR

RAW = EVAL_DIR / "pool_raw"
SOURCES = (("gemini", "gm"), ("copilot", "cp"), ("chatgpt", "gp"))
TURN_SEP = "→"


def sha256(data: bytes) -> str:
    """Baytların SHA-256 hex özeti."""
    return hashlib.sha256(data).hexdigest()


def load_sources(raw: Path = RAW) -> list[dict]:
    """Ham dosyaları doğrular ve kimlikli kayıtlara çevirir: {'id', 'source', 'messages'}; metin değiştirilmez,
    yalnızca çok turlu satır ' → ' işaretinden turlara bölünür (turların baş/son boşlukları atılır)."""
    records = []
    for name, prefix in SOURCES:
        data = (raw / f"{name}.txt").read_bytes()
        want = (raw / f"{name}.sha256").read_text(encoding="utf-8").split()[0]
        assert sha256(data) == want, f"{name}.txt değişmiş"
        lines = [x for x in data.decode("utf-8").split("\n") if x.strip()]
        for i, line in enumerate(lines, 1):
            records.append({"id": f"{prefix}{i:02d}", "source": name,
                            "messages": [t.strip() for t in line.split(TURN_SEP)]})
    return records


def to_jsonl(records: list[dict]) -> bytes:
    """Kayıtları LF satır sonlu, UTF-8 JSONL baytlarına çevirir."""
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records).encode("utf-8")


def seed_from(data: bytes) -> int:
    """Tohum: verinin SHA-256'sının ilk 8 hex karakteri tamsayı olarak."""
    return int(sha256(data)[:8], 16)


def split_pool(records: list[dict], seed: int) -> tuple[list[dict], list[dict]]:
    """Kaynağa göre katmanlı bölme: her kaynağın kimlikleri tohumla karıştırılır, ilk yarısı geliştirme, kalanı test.
    Kaynaklar sabit sırayla işlenir; çıktılar kimliğe göre sıralıdır."""
    rng = random.Random(seed)
    dev, test = [], []
    for name, _ in SOURCES:
        group = sorted((r for r in records if r["source"] == name), key=lambda r: r["id"])
        rng.shuffle(group)
        half = len(group) // 2
        dev += group[:half]
        test += group[half:]
    return sorted(dev, key=lambda r: r["id"]), sorted(test, key=lambda r: r["id"])


def write(name: str, data: bytes) -> str:
    """Dosyayı ve SHA-256'sını yazar; özeti döner."""
    (EVAL_DIR / f"{name}.jsonl").write_bytes(data)
    digest = sha256(data)
    (EVAL_DIR / f"{name}.sha256").write_text(f"{digest}  {name}.jsonl\n", encoding="utf-8", newline="\n")
    return digest


def main() -> None:
    """Birleştirir, böler, dondurur; yalnızca sayı ve özetleri yazdırır."""
    records = load_sources()
    pool = to_jsonl(records)
    seed = seed_from(pool)
    dev, test = split_pool(records, seed)
    print(f"pool_v1: {len(records)} kayıt, sha256 {write('pool_v1', pool)}, tohum {seed}")
    print(f"pool_dev: {len(dev)} kayıt, sha256 {write('pool_dev', to_jsonl(dev))}")
    print(f"pool_test: {len(test)} kayıt (KİLİTLİ, içerik yazdırılmaz), sha256 {write('pool_test', to_jsonl(test))}")


if __name__ == "__main__":
    main()
