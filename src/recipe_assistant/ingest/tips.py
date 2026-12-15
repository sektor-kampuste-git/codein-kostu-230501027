"""Başlığı tarif yerine teknik/ipucu anlatan kayıtları işaretler (silinmez, yalnızca aday)."""
import re

from recipe_assistant.ingest.ingredients import tr_lower

TIP_RE = re.compile(
    r"\b(nasıl|saklama|saklanır|yöntemi?|ayıklanır|kurutulur|mühürlenir|kavrulur|pişirilir)\b"
)


def is_tip_candidate(title: str) -> bool:
    """Başlık tarif yerine teknik/ipucu anlatıyorsa True ('Nasıl Közlenir', 'Saklama Yöntemi')."""
    return bool(TIP_RE.search(tr_lower(title)))
