"""Dışlanan malzeme (acı baharat, alerjen) yalnızca yapılışta geçiyorsa tarif elenmez; kart ve yanıt kodla uyarır."""
from types import SimpleNamespace

import pytest

from recipe_assistant.api.service import ChatService
from recipe_assistant.assistant import Turn
from recipe_assistant.llm.analysis import ConversationState
from recipe_assistant.llm.answer import SYSTEM_PROMPT, Answer
from recipe_assistant.retrieval.traits import SPICY, excluded_in_steps, hot_in_steps


@pytest.mark.parametrize("steps, found", [
    ("Renk için Kırmızı Toz Biber ekleyin.", ["kırmızı toz biber"]), ("Üzerine pul biber ve isot serpin, pul biber iyidir.", ["pul biber", "isot"]),
    ("Acı biber doğrayın.", ["acı biber"]), ("İsteğe göre sucuk ekleyin.", ["sucuk"]),
    ("Kırmızı biberi közleyin, dolmalık biber doldurun.", []), ("Tatlı toz biber ve karabiber ekleyin.", []),
    ("Tatlı kırmızı toz biber serpin.", []), ("Acı badem koyun.", []), ("Sucuksuz da olur.", [])])
def test_hot_in_steps(steps, found):
    assert hot_in_steps(steps) == found


def reply(answer, excluded=(SPICY,), steps="Renk vermesi için kırmızı toz biber ekleyebilirsiniz."):
    turn = Turn(Answer(answer, recipe_ids=["kavurma-1"], titles=["Kavurma"], cited_ids=["kavurma-1"]), [], "category", "llm")
    bot = SimpleNamespace(respond=lambda message, state: turn)
    details = SimpleNamespace(detail=lambda rid: SimpleNamespace(steps_text=steps))
    return ChatService(bot, bot, details).chat("s", "kahvaltılık", ConversationState(excluded=list(excluded)))


def test_card_and_note_warn_with_recipe_name():
    r = reply("Kavurma [kavurma-1] yapabilirsiniz.")
    assert r.recipes[0].warning == "Yapılışta kırmızı toz biber geçiyor; acı yemiyorsanız koymayın."
    assert r.notes == ["Not: Kavurma: yapılışta kırmızı toz biber geçiyor; acı yemiyorsanız koymayın."]


@pytest.mark.parametrize("answer, noted", [
    ("Kavurma [kavurma-1]: kırmızı toz biberi eklemezsen acı olmaz.", False), ("Kavurma [kavurma-1]: toz biberi atlayın.", False),
    ("Kavurma [kavurma-1]: kırmızı toz biber ekleyin.", True), ("Toz biberi atlayın. Kavurma [kavurma-1] güzeldir.", True)])
def test_note_not_repeated_when_llm_already_warned(answer, noted):
    r = reply(answer)
    assert bool(r.notes) is noted and r.recipes[0].warning


def test_no_warning_without_filter_or_spice():
    assert reply("Kavurma [kavurma-1].", excluded=()).recipes[0].warning is None
    r = reply("Kavurma [kavurma-1].", steps="Tuz ekleyin.")
    assert r.recipes[0].warning is None and not r.notes


NUTS = ("ceviz", "fındık", "fıstık", "badem", "çikolata sosu")


@pytest.mark.parametrize("steps, excluded, found", [
    ("Üzerine ceviz ya da yeşil toz fıstık serpin.", NUTS, ["ceviz", "fıstık"]), ("Kırık cevizi ekleyin.", ("ceviz",), ["ceviz"]),
    ("Fındık büyüklüğünde parçalar koparın.", NUTS, []), ("Cevizden biraz küçük, ceviz iriliğinde yuvarlayın.", NUTS, []),
    ("Hindistan cevizine bulayın, muskat cevizi rendeleyin.", NUTS, []), ("Fındık lahmacunları pişirin.", NUTS, []),
    ("Cevizsiz de olur.", NUTS, []), ("Nutella sürün.", ("fındık", "çikolata sosu"), ["fındık"]),
    ("Susam serpin, simit şeklini verin.", ("susam", "tahin", "simit"), ["susam"]), ("Susam serpin.", NUTS, []),
    ("Hamuru yoğurduktan sonra yoğurt ile servis edin.", ("süt", "yoğurt"), ["yoğurt"]),
    ("Süt mısırı haşlayın, hindistan cevizi sütü koyun.", ("süt",), []), ("Patatesin nişastasını yıkayın.", ("nişasta",), []),
    ("Mısır unu ve badem unu koyun, unutmayın.", ("un",), []), ("Tezgahı unlayın.", ("un",), ["un"]),
    ("Patlıcan balığını kızartın. Tavuk midye tava.", ("balık", "karides"), []), ("Kabukları soyarak doğrayın.", ("soya sosu",), [])])
def test_excluded_in_steps(steps, excluded, found):
    assert excluded_in_steps(steps, list(excluded)) == found


def test_allergen_only_in_steps_warns_on_card_and_in_answer():
    r = reply("Kavurma [kavurma-1] yapabilirsiniz.", NUTS, "Üzerine fındık ya da ceviz serpin.")
    assert r.recipes[0].warning == "Yapılışta ceviz, fındık geçiyor; alerjiniz varsa ya da istemiyorsanız koymayın."
    assert r.notes == [f"Not: Kavurma: y{r.recipes[0].warning[1:]}"]
    assert not reply("Kavurma [kavurma-1]: fındık ve ceviz koymayın.", NUTS, "Üzerine fındık ya da ceviz serpin.").notes
    both = reply("Kavurma [kavurma-1].", (SPICY, "ceviz"), "Ceviz ve pul biber serpin.").recipes[0].warning
    assert "pul biber" in both and "ceviz" in both


def nut_reply(message, excluded, lines=("1 su bardağı ceviz içi", "1 su bardağı süt"), steps="Pişirin.", answer="Kavurma [kavurma-1]."):
    turn = Turn(Answer(answer, recipe_ids=["kavurma-1"], titles=["Kavurma"], cited_ids=["kavurma-1"]), [], "category", "llm")
    bot = SimpleNamespace(respond=lambda message, state: turn)
    details = SimpleNamespace(detail=lambda rid: SimpleNamespace(steps_text=steps, ingredients=[SimpleNamespace(raw=x) for x in lines]))
    return ChatService(bot, bot, details).chat("s", "başka öner", ConversationState(messages=[message], excluded=list(excluded)))


@pytest.mark.parametrize("message, excluded, lines, steps, nuts, to", [
    ("Çocuğumun fıstık alerjisi var", ["fıstık"], ["1 su bardağı ceviz içi"], "Pişirin.", "ceviz", "fıstığa"),
    ("Cevize alerjim var", ["ceviz"], ["Badem", "Toz fıstık"], "Pişirin.", "fıstık, badem", "cevize"),
    ("Fındık ve ceviz alerjim var", ["fındık", "ceviz", "çikolata sosu"], ["süt"], "Badem serpin.", "badem", "cevize ya da fındığa")])
def test_single_nut_allergy_warns_about_other_nuts(message, excluded, lines, steps, nuts, to):
    r = nut_reply(message, excluded, lines, steps)
    rest = (f"{to} alerjisi olan bazı kişiler diğer kuruyemişlere de tepki verebilir. Emin değilseniz doktorunuza danışın "
            "ya da 'kuruyemiş alerjim var' yazın.")
    assert r.recipes[0].warning == f"Tarifte {nuts} var; {rest}"
    assert r.notes == [f"Not: Diğer kuruyemişler: Kavurma ({nuts}); {rest}"]


@pytest.mark.parametrize("message, excluded, lines", [
    ("Kuruyemiş alerjim var", NUTS, ["1 su bardağı ceviz içi"]), ("Fıstık sevmiyorum", ["fıstık"], ["ceviz"]), ("Süte alerjim var", ["süt"], ["ceviz"]),
    ("Fıstık alerjim var", ["fıstık"], ["hindistan cevizi", "muskat cevizi"]), ("Fıstık alerjim var", [], ["ceviz"])])  # sonuncu: çip kaldırıldı
def test_no_other_nut_warning(message, excluded, lines):
    r = nut_reply(message, excluded, lines, "Cevizden biraz büyük parçalar koparın.")
    assert r.recipes[0].warning is None and not r.notes


def test_other_nut_warning_joins_step_warning():
    r = nut_reply("Fıstık alerjim var", ["fıstık"], steps="Fıstık serpin.", answer="Kavurma [kavurma-1]: fıstık koymayın.")
    assert "Yapılışta fıstık geçiyor" in r.recipes[0].warning and "Tarifte ceviz var" in r.recipes[0].warning
    assert len(r.notes) == 1 and "ceviz" in r.notes[0]  # LLM yalnızca fıstığı söyledi: ceviz notu düşmez


@pytest.mark.parametrize("said, kept", [
    ("Bu tarifi güvenle yapabilirsiniz [kavurma-1].", "Bu tarifi yapabilirsiniz [kavurma-1]."),
    ("Kavurma [kavurma-1] sizin için güvenlidir. Eti kavurun.", "Kavurma [kavurma-1]. Eti kavurun."),
    ("Kavurma [kavurma-1]. Bu tarif alerjen içermez.", "Kavurma [kavurma-1]."),
    ("Fıstık içermeyen tarif: Kavurma [kavurma-1]. Fıstık içermez.",
     "Fıstık malzeme listesine göre içermeyen tarif: Kavurma [kavurma-1]. Fıstık malzeme listesine göre içermez."),
    ("Bu tarifler bu alerjenleri içermiyor: Kavurma [kavurma-1].",
     "Bu tarifler bu alerjenleri malzeme listesine göre içermiyor: Kavurma [kavurma-1]."),
    ("Kavurma [kavurma-1]. Güvenli olduğunu söyleyemem.", "Kavurma [kavurma-1]. Güvenli olduğunu söyleyemem.")])
def test_no_safety_assurance_in_allergy_conversation(said, kept):
    def ask(history):
        turn = Turn(Answer(said, recipe_ids=["kavurma-1"], titles=["Kavurma"]), [], "category", "llm")
        bot = SimpleNamespace(respond=lambda message, state: turn)
        return ChatService(bot, bot).chat("s", "bunu yapayım mı", ConversationState(messages=history)).answer
    assert ask(["Fındığa alerjim var", "bunu yapayım mı"]) == kept
    assert ask(["bunu yapayım mı"]) == said
    assert "güvence verme" in SYSTEM_PROMPT


@pytest.mark.parametrize("message, lines, found", [
    ("Şeker hastasıyım, tatlı öner", ["1 su bardağı pekmez", "2 yemek kaşığı çiçek balı", "Kuru üzüm"], "pekmez, balı, kuru üzüm"),
    ("Diyabetim var", ["60 gr Bitter Çikolata"], "çikolata"),
    ("Diyabetim var", ["1 dilim bal kabağı", "1 su bardağı süt", "Kuru nane"], None), ("tatlı öner", ["1 su bardağı pekmez"], None)])
def test_diabetes_warns_about_other_sugar_sources(message, lines, found):
    """Diyabet yazıldıysa toz şeker dışındaki şeker kaynakları adıyla uyarılır; tarif elenmez."""
    r = nut_reply(message, [], lines)
    assert [x.id for x in r.recipes] == ["kavurma-1"]
    if found is None:
        assert r.recipes[0].warning is None and not r.notes
    else:
        rest = "bunlar da şeker içerir. Size uygun olup olmadığını doktorunuza sorun."
        assert r.recipes[0].warning == f"Tarifte {found} var; {rest}"
        assert r.notes == [f"Not: Toz şeker dışındaki şeker kaynakları: Kavurma ({found}); {rest}"]


@pytest.mark.parametrize("told, shown", [
    ("Kavurma [kavurma-1] şeker hastaları için uygundur. Afiyet olsun.", "Kavurma [kavurma-1]. Afiyet olsun."),
    ("Şeker hastalarına uygun olan **Kavurma** [kavurma-1] pişirilir.", "**Kavurma** [kavurma-1]."),
    ("Şeker içermeyen tek seçenek Kavurma [kavurma-1].", "malzeme listesine göre eklenmiş şeker içermeyen tek seçenek Kavurma [kavurma-1]."),
    ("Şekerpare bu durumunuz için uygun değildir.", "Şekerpare bu durumunuz için uygun değildir."),
    ("Kavurma [kavurma-1] elinizdeki malzemelere uygun.", "Kavurma [kavurma-1] elinizdeki malzemelere uygun.")])
def test_diabetes_drops_llm_assurance(told, shown):
    """Hakem örneği 15: 'şeker hastasına uygun' güvencesi silinir, 'şeker içermez' yalnızca eklenmiş şeker için söylenir."""
    assert nut_reply("Şeker hastasıyım", [], ["süt"], answer=told).answer == shown


def test_ingredient_list_phrase_word_order():
    """'kuruyemiş içermeyen' sıfatında dayanak malzeme adından önce yazılır; zaten yazılmışsa yinelenmez."""
    from recipe_assistant.llm.answer import drop_assurance
    assert drop_assurance("İşte kuruyemiş içermeyen tarifler:") == "İşte malzeme listesine göre kuruyemiş içermeyen tarifler:"
    for told in ("Kek malzeme listesine göre süt içermez.", "Kek malzeme listesine göre içermez."):
        assert drop_assurance(told) == told
