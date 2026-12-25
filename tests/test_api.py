"""Web API testleri: FastAPI TestClient; asistan gerçek `RecipeAssistant`, LLM `FakeLLMClient` (ağ, DB, GPU yok)."""
import json
import re

from fastapi.testclient import TestClient

from recipe_assistant.api.app import STATIC, create_app
from recipe_assistant.api.schemas import HealthResponse
from recipe_assistant.api.service import FALLBACK_NOTE, ChatService, split_answer
from recipe_assistant.api.sessions import InMemorySessionStore, SessionStore
from recipe_assistant.assistant import RecipeAssistant
from recipe_assistant.db.recipes import RecipeCard
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import FakeLLMClient
from recipe_assistant.llm.analysis import LLMAnalyzer, RuleAnalyzer
from recipe_assistant.llm.answer import GroundedAnswerer
from recipe_assistant.retrieval.base import Hit
from recipe_assistant.retrieval.query_parser import QueryParser

PARSER = QueryParser(Dictionary.load())


class Repo:
    def cards(self, ids):
        data = {"menemen-1": RecipeCard("menemen-1", "Menemen", "yumurta, domates, biber", "Pişirin.")}
        return [data[i] for i in ids if i in data]


class Retriever:
    def search(self, q, k):
        return [Hit("menemen-1", 1.0, ["biber"], ["domates", "yumurta"])] if q.ingredients else []


def analysis(**kw):
    base = {"standalone_query": "domates yumurta", "intent": "ingredients", "ingredients": ["domates", "yumurta"]}
    return json.dumps(base | kw, ensure_ascii=False)


def make(llm_replies=None, ttl=1800, max_sessions=100, clock=None):
    llm = FakeLLMClient(llm_replies) if llm_replies is not None else None
    llm_bot = RecipeAssistant(LLMAnalyzer(llm, PARSER), Retriever(), GroundedAnswerer(llm, Repo())) if llm else None
    rule_bot = RecipeAssistant(RuleAnalyzer(PARSER), Retriever(), GroundedAnswerer(None, Repo()))
    store = InMemorySessionStore(ttl, max_sessions, **({"clock": clock} if clock else {}))
    health = lambda: HealthResponse(status="ok", db=True, llm_provider="groq", llm_model="qwen/qwen3.8-27b")  # noqa: E731
    return TestClient(create_app(ChatService(llm_bot, rule_bot), store, health)), llm


def test_store_satisfies_protocol():
    assert isinstance(InMemorySessionStore(10, 2), SessionStore)


def test_health_has_no_secrets():
    c, _ = make([])
    body = c.get("/api/health").json()
    assert body == {"status": "ok", "db": True, "llm_provider": "groq", "llm_model": "qwen/qwen3.8-27b"}
    assert "key" not in json.dumps(body).lower()


def test_assumed_staples_reach_card_and_prompt_unless_mentioned():
    """Pul biber ve tuz karta 'evde var saydım' diye çıkar; kullanıcı yazdıysa ya da dışladıysa çıkmaz."""
    from types import SimpleNamespace
    staples = SimpleNamespace(assumed=lambda rid, known: sorted({"kırmızı pul biber", "tuz"} - known),
                              coverage=lambda q, rid: (0.5, 2, ["biber"]), hit_for=lambda q, rid: None,
                              contains=lambda rid, names: False, owned=lambda rid, have: [])

    def ask(message, llm=None):
        bot = RecipeAssistant(RuleAnalyzer(PARSER), Retriever(), GroundedAnswerer(llm, Repo()), coverage=staples)
        c = TestClient(create_app(ChatService(None, bot), InMemorySessionStore(1800, 100), lambda: None))
        return c.post("/api/chat", json={"message": message}).json()["recipes"][0]

    llm = FakeLLMClient(["Menemen [menemen-1]"])
    card = ask("Domates ve yumurta var", llm)
    assert card["assumed"] == ["kırmızı pul biber", "tuz"] and card["missing"] == ["biber"]
    assert "eksik: biber\nevde var sayılan: kırmızı pul biber, tuz\n" in llm.calls[0]["messages"][1]["content"]
    assert ask("Domates, yumurta ve pul biber var")["assumed"] == ["tuz"]
    assert ask("Domates ve yumurta var, tuzsuz olsun")["assumed"] == ["kırmızı pul biber"]
    c, _ = make()
    assert c.post("/api/chat", json={"message": "Domates ve yumurta var"}).json()["recipes"][0]["assumed"] == []


SCENE = [f"/static/scene/{p.name}" for p in sorted((STATIC / "scene").glob("*.js"))]


def test_index_page_is_turkish_and_safe():
    c, _ = make([])
    page, chat = c.get("/").text, c.get("/static/chat.js").text
    assert 'lang="tr"' in page and "aria-live" in page and "/static/chat.js" in page
    assert 'id="motion"' in page and "tarif-hareket" in chat  # arka plan hareketini durdur/başlat düğmesi
    assert "textContent" in chat and all("innerHTML" not in t for t in (page, chat, *(c.get(p).text for p in SCENE)))


def test_static_assets_have_right_types_and_stay_local():
    """Modül betiği Windows'ta da text/javascript gelmeli; sayfa, stil ve betikler dış adrese istek yazmaz."""
    c, _ = make([])
    types = {"chat.js": "text/javascript", "scene/index.js": "text/javascript", "vendor/three.min.js": "text/javascript",
             "style.css": "text/css", "img/pot.webp": "image/webp", "fonts/figtree-latin-wght-normal.woff2": "font/woff2",
             "assets3d/pot.glb": "model/gltf-binary", "assets3d/studio.hdr": "application/octet-stream"}
    for name, kind in types.items():
        r = c.get(f"/static/{name}")
        assert r.status_code == 200 and r.headers["content-type"].startswith(kind), name
    for path in ("/", "/static/style.css", "/static/chat.js", *SCENE):
        assert "https://" not in c.get(path).text, path


def test_scene_models_exist_and_stay_small():
    """config.js'te adı geçen her model ve ışık dosyası depoda durur; toplamı 4 MB'ı aşmaz."""
    models = STATIC / "assets3d"
    names = set(re.findall(r"'([\w-]+\.(?:glb|hdr))'", (STATIC / "scene" / "config.js").read_text(encoding="utf-8")))
    assert len(names) == 6 and names <= {p.name for p in models.iterdir()}
    assert sum(p.stat().st_size for p in models.iterdir()) <= 4 * 1024 * 1024


def test_static_does_not_leak_source_files():
    c, _ = make([])
    for path in ("/static/", "/static/../app.py", "/static/%2e%2e/app.py", "/static/..%5capp.py"):
        assert c.get(path).status_code == 404, path


def test_chat_llm_mode_with_recipe_cards_and_notes():
    c, llm = make([analysis(), "Menemen yapabilirsiniz [menemen-1]."])
    r = c.post("/api/chat", json={"message": "Domates ve yumurta var, kaç kişilik olur?"}).json()
    assert r["mode"] == "llm" and r["kind"] == "answer" and "Menemen yapabilirsiniz" in r["answer"]
    assert r["recipes"] == [{"id": "menemen-1", "title": "Menemen", "matched": ["domates", "yumurta"],
                             "missing": ["biber"], "assumed": [], "warning": None}]
    assert any("porsiyon" in n for n in r["notes"]) and "Kaynak tarifler" not in r["answer"]
    assert len(llm.calls) == 2


def test_llm_timeout_falls_back_to_rules_mode():
    c, _ = make([RuntimeError("bekleme sınırı"), RuntimeError("bekleme sınırı"), RuntimeError("429")])
    r = c.post("/api/chat", json={"message": "Domates ve yumurta var"}).json()
    assert r["mode"] == "kural" and FALLBACK_NOTE in r["notes"] and r["recipes"][0]["id"] == "menemen-1"


def test_session_carries_state_and_reset_starts_new():
    c, _ = make([analysis(), "[menemen-1]", analysis(ingredients=[]), "[menemen-1]",
                 analysis(intent="vague", ingredients=[])])
    s = c.post("/api/chat", json={"message": "Domates ve yumurta var"}).json()["session_id"]
    assert c.post("/api/chat", json={"session_id": s, "message": "Başka?"}).json()["session_id"] == s
    assert c.post("/api/session/reset", json={"session_id": s}).json() == {"status": "ok"}
    assert c.post("/api/chat", json={"session_id": s, "message": "Merhaba"}).json()["session_id"] != s


def test_validation_and_length_limit():
    c, llm = make([])
    assert c.post("/api/chat", json={"message": ""}).status_code == 422
    assert c.post("/api/chat", json={"message": " \n\t "}).status_code == 422
    assert c.post("/api/chat", json={"message": "x" * 501}).status_code == 422
    assert c.post("/api/chat", json={"session_id": "s" * 65, "message": "a"}).status_code == 422
    assert c.post("/api/session/reset", json={}).status_code == 422
    assert llm.calls == []


def test_session_limit_and_expiry():
    now = [0.0]
    store = InMemorySessionStore(ttl_s=10, max_sessions=2, clock=lambda: now[0])
    a, _ = store.get_or_create(None)
    store.get_or_create(None)
    store.get_or_create(None)  # en eski (a) düşer
    assert store.get_or_create(a)[0] != a
    b, state = store.get_or_create(None)
    assert store.get_or_create(b) == (b, state)
    now[0] = 11.0
    assert store.get_or_create(b)[0] != b


def test_unexpected_error_returns_generic_message():
    class Boom:
        def respond(self, message, state):
            raise RuntimeError("gizli ayrıntı /yol/dosya.py")

    health = lambda: HealthResponse(status="ok", db=True, llm_provider=None, llm_model=None)  # noqa: E731
    c = TestClient(create_app(ChatService(None, Boom()), InMemorySessionStore(10, 2), health),
                   raise_server_exceptions=False)
    r = c.post("/api/chat", json={"message": "a"})
    assert r.status_code == 500 and "gizli" not in r.text and "Traceback" not in r.text


def test_split_answer_separates_sources_and_notes():
    text = "Menemen yapın [m-1].\n\nKaynak tarifler (veriden):\n- Menemen [m-1] — eksik: yok\nNot: Kalori bilgisi veride yok."
    assert split_answer(text) == ("Menemen yapın [m-1].", ["Not: Kalori bilgisi veride yok."])


class Details:
    def detail(self, rid):
        from recipe_assistant.db.recipes import IngredientRow, RecipeDetail
        if rid != "menemen-1":
            return None
        return RecipeDetail("menemen-1", "Menemen", [
            IngredientRow(None, "3 adet yumurta", 3.0, 3.0, "adet", "yumurta", None, False, ["yumurta"]),
            IngredientRow("Üzeri İçin", "1/2 demet maydanoz", 0.5, 0.5, "demet", "maydanoz", None, True, ["maydanoz"])],
            "Domatesleri doğrayın.Önceden ısıtılmış 180 derecede 10 dakika pişirin.", None, None, None)


def make_with_details():
    rule_bot = RecipeAssistant(RuleAnalyzer(PARSER), Retriever(), GroundedAnswerer(None, Repo()))
    health = lambda: HealthResponse(status="ok", db=True, llm_provider=None, llm_model=None)  # noqa: E731
    return TestClient(create_app(ChatService(None, rule_bot, Details()), InMemorySessionStore(10, 2), health))


def test_recipe_detail_endpoint_schema():
    r = make_with_details().get("/api/recipes/menemen-1")
    assert r.status_code == 200
    b = r.json()
    assert b["id"] == "menemen-1" and b["title"] == "Menemen"
    assert b["steps"] == ["Domatesleri doğrayın.", "Önceden ısıtılmış 180 derecede 10 dakika pişirin."]
    assert b["cooking_details"] == [{"text": "180 derecede", "kind": "sicaklik", "step": 2},
                                    {"text": "10 dakika", "kind": "sure", "step": 2}]
    assert b["ingredients"][1] == {"group": "Üzeri İçin", "raw": "1/2 demet maydanoz", "quantity": "0,5",
                                   "unit": "demet", "name": "maydanoz", "note": None, "optional": True,
                                   "canonicals": ["maydanoz"]}
    assert b["ingredients"][0]["quantity"] == "3"
    assert b["servings"] is None and b["total_min"] is None


def test_recipe_detail_404_and_id_validation():
    c = make_with_details()
    assert c.get("/api/recipes/yok-1").status_code == 404
    for bad in ["MENEMEN", "a'; drop table recipes;--", "a" * 121, "-menemen", "menemen_1", "m%20e"]:
        assert c.get(f"/api/recipes/{bad}").status_code in (404, 422), bad
    assert c.get("/api/recipes/a%27%3B--").status_code == 422


def test_recipe_detail_without_source_is_404():
    c, _ = make([])
    assert c.get("/api/recipes/menemen-1").status_code == 404


def test_concurrent_chat_requests_are_not_serialized():
    """LLM'siz modda dört eşzamanlı /api/chat: servis kilidi yok, istekler aynı anda işlenir (havuz DB tarafını taşır)."""
    import threading
    import time

    active, peak, lock = [0], [0], threading.Lock()

    class SlowRetriever:
        def search(self, q, k):
            with lock:
                active[0] += 1
                peak[0] = max(peak[0], active[0])
            time.sleep(0.3)
            with lock:
                active[0] -= 1
            return [Hit("menemen-1", 1.0, [], ["domates"])]

    rule_bot = RecipeAssistant(RuleAnalyzer(PARSER), SlowRetriever(), GroundedAnswerer(None, Repo()))
    health = lambda: HealthResponse(status="ok", db=True, llm_provider=None, llm_model=None)  # noqa: E731
    client = TestClient(create_app(ChatService(None, rule_bot), InMemorySessionStore(60, 10), health))
    codes = []
    threads = [threading.Thread(target=lambda: codes.append(
        client.post("/api/chat", json={"message": "domates ve yumurta var"}).status_code)) for _ in range(4)]
    t0 = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert codes == [200] * 4 and peak[0] > 1 and time.perf_counter() - t0 < 1.0, (codes, peak[0])


def test_security_headers_on_every_response():
    """Sayfa, statik dosya, API, hata ve 500 yanıtlarında başlıklar var; HSTS yalnızca https isteğinde."""
    class Boom:
        def respond(self, *a, **k):
            raise RuntimeError("gizli")
    c = TestClient(create_app(ChatService(None, Boom()), InMemorySessionStore(10, 2), lambda: None), raise_server_exceptions=False)
    replies = [c.get("/"), c.get("/static/chat.js"), c.get("/yok"), c.get("/favicon.ico"), c.post("/api/chat", json={"message": ""}),
               c.post("/api/chat", json={"message": "çorba"})]
    assert [r.status_code for r in replies] == [200, 200, 404, 200, 422, 500]
    for r in replies:
        assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
        assert r.headers["referrer-policy"] == "same-origin" and "default-src 'self'" in r.headers["content-security-policy"]
        assert "strict-transport-security" not in r.headers
    assert replies[0].headers["content-security-policy"].count("'sha256-") == 2
    assert "strict-transport-security" in c.get("/", headers={"X-Forwarded-Proto": "https"}).headers
