"""Kaynağa dayalı yanıt üretimi.

Kurallar KODLA uygulanır, LLM'e bırakılmaz:
- Getirici boş dönerse LLM çağrılmaz: belirsiz soruda soru sorulur, diğerlerinde "veride bulunamadı" şablonu döner.
- Eksik malzemeler ve kapsam getiriciden (yapısal eşleştirici) gelir; yanıtın sonuna kodla eklenir.
- LLM her öneride `[tarif-id]` ile atıf verir; dönen sette olmayan atıflar metinden çıkarılır ve loglanır.
- Porsiyon/süre veride yok: soru bunları soruyorsa yanıta kodla not eklenir.
- İkame/değişiklik sorusu (kodla tespit: 'yerine', 'olmadan', '-sız yapsak'...) ya da yanıtta 'yerine' geçiyorsa
  "genel öneri, kaynak veride yok" notunu kod ekler; LLM'e bırakılmaz.
LLM hatasında yalnızca kodla üretilen kaynak listesi döner (asistan çökmez).
"""
from __future__ import annotations

import difflib
import logging
import re
from dataclasses import dataclass, field

from recipe_assistant.db.recipes import RecipeCard, RecipeSource
from recipe_assistant.llm import LLMClient, LLMError
from recipe_assistant.retrieval.base import Hit

log = logging.getLogger(__name__)

NOT_FOUND = ("Aradığınız tarifi veri setimde bulamadım{dish}. Uydurma bir tarif vermek istemem; "
             "elinizdeki malzemeleri yazarsanız veriden uygun tarifleri önerebilirim.")
CLARIFY = ("Size uygun bir tarif bulabilmem için biraz daha bilgi verir misiniz? Örneğin elinizdeki malzemeler, "
           "istediğiniz yemek türü (çorba, tatlı, ana yemek...) ya da aklınızdaki bir yemek adı.")
NO_META = "Not: Veri setinde porsiyon ve pişirme süresi bilgisi yok; bu yüzden kişi sayısı/süre veremiyorum."
SUBSTITUTE_TAG = "(genel öneri, kaynak veride yok)"
SUBSTITUTE_NOTE = f"Not: Malzeme değişikliği/ikame önerileri {SUBSTITUTE_TAG}; tarifin aslı yukarıdaki kaynaktadır."
SUBST_RE = re.compile(r"\byerine\b|olmadan|olmasa|koymasak|kullanmasak|katmasak|değiştir|s[ıiuü]z (?:yap|olur|ol)",
                      re.IGNORECASE)
# LLM yanıtı "veride/listede yok" diyor mu (yemek adı soruldu, bulunan tarifler o yemek değil).
# Kapsam dışı bilgi notları (kodla): (soruda arandığı kalıp, not, yalnızca tarif yapılışında geçmiyorsa eklenecek sözcük)
OUT_OF_SCOPE_NOTES: list[tuple[re.Pattern, str, str | None]] = [
    (re.compile(r"kalori|besin değer|protein", re.IGNORECASE),
     "Not: Kalori ve besin değeri bilgisi veride yok.", None),
    (re.compile(r"maliyet|ucuz|pahalı|ekonomik|fiyat", re.IGNORECASE),
     "Not: Maliyet/fiyat bilgisi veride yok.", None),
    (re.compile(r"kaç derece|sıcaklı", re.IGNORECASE),
     "Not: Pişirme sıcaklığı bu tariflerin yapılışında geçmiyor; veride yok.", "derece"),
    (re.compile(r"air ?fryer|mikrodalga|düdüklü|fırınım yok|fırınsız|blender|tek tava", re.IGNORECASE),
     f"Not: Mutfak ekipmanına göre uyarlama veride yok; bu konudaki öneriler {SUBSTITUTE_TAG}.", None),
    (re.compile(r"glutensiz|vegan|vejetaryen|et yemiyorum|şekersiz|laktozsuz|diyet|az yağlı", re.IGNORECASE),
     f"Not: Diyet uygunluğu veride işaretli değil; malzemeleri kontrol edin {SUBSTITUTE_TAG}.", None),
    (re.compile(r"menü|yanına (?:ne|hangi)|yanında ne", re.IGNORECASE),
     f"Not: Menü/yemek eşleştirme bilgisi veride yok; öneriler {SUBSTITUTE_TAG}.", None),
    (re.compile(r"ertesi gün|önceden hazırla|dolaba koy|sakla", re.IGNORECASE),
     "Not: Saklama bilgisi veride yok.", None),
]
REFUSAL_RE = re.compile(r"(?:veri(?:de|\s*set(?:in)?de)|liste(?:sin)?de|tarifler(?:de|in|i)?)[^.]{0,80}(?:\byok\b|bulun(?:mu|ma))",
                        re.IGNORECASE)
META_RE = re.compile(r"kaç kişi|kişilik|porsiyon|ne kadar sür|kaç dakika|dakika|süre|saat", re.IGNORECASE)
CITE_RE = re.compile(r"\[([a-z0-9][a-z0-9-]{2,})\]")

SYSTEM_PROMPT = f"""Türkçe yemek tarifi asistanısın. YALNIZCA aşağıda verilen tariflere dayanarak yanıt ver.
Kurallar:
- Her öneride ya da tarif bilgisinde tarifin kimliğini köşeli parantezle ver: [tarif-id]. Verilmeyen tarif uydurma.
- Eksik malzemeleri kendin hesaplama; verilen "eksik" listesini kullan.
- Porsiyon, kişi sayısı ve pişirme süresi veride YOK: sorulursa bilgi olmadığını söyle, sayı uydurma.
- Bir malzemenin yerine başka bir şey önerirsen cümlenin sonuna "{SUBSTITUTE_TAG}" yaz.
- Kısa ve doğal Türkçe yaz; en fazla 3 tarif öner. Adımları kısaltarak anlat."""


@dataclass
class Answer:
    """Asistan yanıtı ve denetim bilgileri."""

    text: str
    recipe_ids: list[str] = field(default_factory=list)
    titles: list[str] = field(default_factory=list)
    cited_ids: list[str] = field(default_factory=list)
    dropped_citations: list[str] = field(default_factory=list)
    kind: str = "answer"  # answer | not_found | clarify | fallback
    llm_calls: int = 0


class GroundedAnswerer:
    """Getirici sonuçlarından kaynaklı yanıt üretir. `k` tarif, tarif başına `steps_chars` karakter yapılış."""

    def __init__(self, llm: LLMClient | None, repo: RecipeSource, k: int = 3, steps_chars: int = 500,
                 max_tokens: int = 1500) -> None:  # akıl yürütme tokenları dahil (gpt-oss)
        self.llm, self.repo, self.k, self.steps_chars, self.max_tokens = llm, repo, k, steps_chars, max_tokens

    def context(self, cards: list[RecipeCard], hits: dict[str, Hit]) -> str:
        """LLM bağlamı: başlık, kanonik malzemeler, eksikler (kodla hesaplanmış), kısaltılmış yapılış."""
        out = []
        for c in cards:
            miss = hits[c.recipe_id].missing
            steps = c.steps if len(c.steps) <= self.steps_chars else c.steps[: self.steps_chars].rsplit(" ", 1)[0] + " …"
            out.append(f"[{c.recipe_id}] {c.title}\nmalzemeler: {c.ingredients}\n"
                       + (f"eksik: {', '.join(m.lstrip('?') for m in miss) or 'yok'}\n" if miss is not None else "")
                       + f"yapılış: {steps}")
        return "\n\n".join(out)

    def answer(self, question: str, hits: list[Hit], intent: str, dish_name: str | None = None) -> Answer:
        """Yanıtı üretir; boş sonuçta LLM çağrılmadan şablon döner."""
        if not hits:
            if intent == "vague":
                return Answer(CLARIFY, kind="clarify")
            return Answer(NOT_FOUND.format(dish=f" ({dish_name})" if dish_name else ""), kind="not_found")
        top = hits[: self.k]
        cards = self.repo.cards([h.recipe_id for h in top])
        by_id = {h.recipe_id: h for h in top}
        ids = [c.recipe_id for c in cards]
        ans = Answer("", recipe_ids=ids, titles=[c.title for c in cards])
        text = ""
        if self.llm is not None:
            messages = [{"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": f"Tarifler:\n{self.context(cards, by_id)}\n\nSoru: {question}"}]
            try:
                ans.llm_calls = 1
                text = self.llm.complete(messages, max_tokens=self.max_tokens, temperature=0.2).text.strip()
            except LLMError as e:
                log.warning("Yanıt üretimi başarısız, kaynak listesine düşülüyor: %s", e)
                ans.kind = "fallback"
        else:
            ans.kind = "fallback"
        text, ans.cited_ids, ans.dropped_citations = self.check_citations(text, set(ids))
        heading = "Kaynak tarifler (veriden):"
        if dish_name and REFUSAL_RE.search(text):
            # sorulan yemek veride yok: ilgisiz kaynak listesi gösterilmez; yalnızca LLM'in atıf verdiği
            # ve aramada dönen tarifler "benzer" başlığıyla kalır
            ans.kind = "not_found"
            cards = [c for c in cards if c.recipe_id in ans.cited_ids]
            ans.recipe_ids, ans.titles = [c.recipe_id for c in cards], [c.title for c in cards]
            heading = "Benzer tarifler (veriden, sorduğunuz yemek değil):"
        ans.text = self.finalize(text, question, cards, by_id, heading)
        return ans

    @staticmethod
    def check_citations(text: str, allowed: set[str]) -> tuple[str, list[str], list[str]]:
        """Dönen sette olmayan `[id]` atıflarını çıkarır (loglar); sette çok benzeri olan (harf hatası) düzeltilir.
        (metin, geçerli atıflar, çıkarılanlar)"""
        cited, dropped = [], []
        for cid in CITE_RE.findall(text):
            near = difflib.get_close_matches(cid, sorted(allowed), n=1, cutoff=0.9) if cid not in allowed else []
            if near:  # LLM kimliği harf hatasıyla yazdı ('havucu-' / 'havuclu-'): sette olanla düzeltilir
                log.info("Atıf düzeltildi: %s -> %s", cid, near[0])
                text = text.replace(f"[{cid}]", f"[{near[0]}]")
                cid = near[0]
            (cited if cid in allowed else dropped).append(cid)
        for cid in dropped:
            log.warning("Sonuç kümesinde olmayan atıf çıkarıldı: %s", cid)
            text = text.replace(f"[{cid}]", "")
        return text, list(dict.fromkeys(cited)), list(dict.fromkeys(dropped))

    @staticmethod
    def finalize(text: str, question: str, cards: list[RecipeCard], hits: dict[str, Hit],
                 heading: str = "Kaynak tarifler (veriden):") -> str:
        """Kodla eklenen bölümler: kaynaklar + eksik malzemeler (kart yoksa bölüm yok), porsiyon/süre, ikame ve
        kapsam dışı bilgi notları (kalori, maliyet, sıcaklık, ekipman, diyet, menü, saklama)."""
        lines = [text] if text else ["Veriden bulduğum tarifler:"]
        if cards:
            lines.append("\n" + heading)
            for c in cards:
                miss = hits[c.recipe_id].missing
                extra = f" — eksik: {', '.join(m.lstrip('?') for m in miss) or 'yok'}" if miss is not None else ""
                lines.append(f"- {c.title} [{c.recipe_id}]{extra}")
        if META_RE.search(question):
            lines.append(NO_META)
        steps = " ".join(c.steps for c in cards).lower()
        for pattern, note, unless in OUT_OF_SCOPE_NOTES:
            if pattern.search(question) and not (unless and unless in steps):
                lines.append(note)
        if SUBST_RE.search(question) or "yerine" in text.lower():
            lines.append(SUBSTITUTE_NOTE)
        return "\n".join(lines)
