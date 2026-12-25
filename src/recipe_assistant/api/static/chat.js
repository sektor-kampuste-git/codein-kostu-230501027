// Sohbet ekranı: mesajlar, tarif kartları, malzeme şeridi ve tarif paneli.
// Güvenlik: kullanıcı, model ve veritabanı metni yalnızca textContent ile basılır (HTML olarak yorumlanmaz).
const app = document.getElementById("app"), log = document.getElementById("log"),
      form = document.getElementById("form"), input = document.getElementById("msg"), send = document.getElementById("send"),
      panel = document.getElementById("panel"), panelTitle = document.getElementById("panel-title"),
      panelSrc = document.getElementById("panel-src"), panelBody = document.getElementById("panel-body"),
      panelClose = document.getElementById("panel-close"), scrim = document.getElementById("scrim");
const sheetMedia = window.matchMedia("(max-width: 1023px)");
let sessionId = null, opener = null, activeCard = null, loadToken = 0;
let busy = false, convo = 0;  // busy: yanıt bekleniyor (ikinci istek gitmez); convo: yeni sohbette eski yanıt yok sayılır
const MAX = 500, counter = document.getElementById("counter");
const tools = document.getElementById("panel-tools"), toolStatus = document.getElementById("tool-status");
const strip = document.getElementById("strip");
const STORE = "tarif-sohbet";  // sessionStorage: yalnız bu sekme; yenilemede konuşma geri gelir
let chatLog = [], restoredSession = null, current = null;  // current: paneldeki tarif (kopyala/yazdır)

// Örnek soruların simgeleri (24x24 çizgi yolları)
const EXAMPLES = [
  { text: "Evde patates, yumurta ve soğan var, akşama ne yapabilirim?",
    icon: "M4 10h16l-1.5 8.2a2 2 0 0 1-2 1.8h-9a2 2 0 0 1-2-1.8zM8 10l3-6M16 10l-3-6M9.5 13.5v3M14.5 13.5v3" },
  { text: "Mercimek çorbası nasıl yapılır?",
    icon: "M3.5 12h17a8.5 8.5 0 0 1-5 7.5h-7a8.5 8.5 0 0 1-5-7.5zM9 8.5c-1-1.4 1-2.1 0-3.8M13 8.5c-1-1.4 1-2.1 0-3.8" },
  { text: "Kıymam var ama soğan sevmiyorum, ne önerirsin?",
    icon: "M12 7c3.8 1 6.5 3.2 6.5 6.7S15.6 20 12 20s-6.5-2.8-6.5-6.3S8.2 8 12 7zM12 7c.2-1.5 0-2.7-1-4M12 7c.3-1.3 1-2.3 2.2-3M4 4l16 16.5" },
  { text: "Misafirler için 3 tatlı önerir misin?",
    icon: "M4 20h16M5 20v-6.5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2V20M5 15.5c1.8 1.6 3 1.6 4.7 0 1.6 1.6 3 1.6 4.6 0 1.7 1.6 3 1.6 4.7 0M12 11.5V8M12 5.2v-.7" },
];

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

// Çizgi simge: yalnızca süs, ekran okuyucu atlar
function lineIcon(path) {
  const NS = "http://www.w3.org/2000/svg", box = el("span", "ic"), svg = document.createElementNS(NS, "svg");
  const p = document.createElementNS(NS, "path");
  svg.setAttribute("viewBox", "0 0 24 24"); p.setAttribute("d", path);
  box.setAttribute("aria-hidden", "true"); svg.appendChild(p); box.appendChild(svg);
  return box;
}

// LLM yanıtındaki sınırlı Markdown: **kalın**, *italik*, [tarif-id] -> Kaynak düğmesi. Yalnızca DOM düğümü ve
// textContent: yanıttaki HTML etiketleri, bağlantılar ve görseller metin olarak kalır, çalışmaz.
function inline(parent, text, refs) {
  const re = /\*\*([^*\n]+?)\*\*|\*([^*\s][^*\n]*?)\*|\[([a-z0-9][a-z0-9-]{2,})\]/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) parent.appendChild(document.createTextNode(text.slice(last, m.index)));
    if (m[1] !== undefined) { const b = el("strong"); inline(b, m[1], refs); parent.appendChild(b); }
    else if (m[2] !== undefined) { const i = el("em"); inline(i, m[2], refs); parent.appendChild(i); }
    else if (refs.has(m[3])) parent.appendChild(refs.get(m[3])());
    else parent.appendChild(document.createTextNode(m[0]));  // yanıtın kaynak kümesinde olmayan kimlik ham kalır
    last = re.lastIndex;
  }
  if (last < text.length) parent.appendChild(document.createTextNode(text.slice(last)));
}

// Satır düzeyi: paragraf, numaralı ve maddeli liste (bir düzey iç içe); başlık, alıntı ve kod işaretleri temizlenir.
function renderAnswer(text, refs) {
  const root = el("div", "answer");
  let para = null, list = null, sub = null, lastLi = null;
  for (const raw of text.split("\n")) {
    const line = raw.replace(/`/g, "");
    if (!line.trim() || /^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) { para = list = sub = lastLi = null; continue; }
    const item = line.match(/^(\s*)([*+-]|\d{1,3}[.)])\s+(.*)$/);
    if (item) {
      const ordered = /\d/.test(item[2]), nested = item[1].length >= 2 && lastLi !== null;
      const li = el("li");
      if (nested) {
        if (!sub) { sub = el(ordered ? "ol" : "ul"); lastLi.appendChild(sub); }
        sub.appendChild(li);
      } else {
        if (!list || (list.tagName === "OL") !== ordered) { list = el(ordered ? "ol" : "ul"); root.appendChild(list); }
        if (ordered) li.value = parseInt(item[2], 10);  // boş satırla bölünen listede numara korunur
        list.appendChild(li); lastLi = li; sub = null;
      }
      inline(li, item[3], refs); para = null;
      continue;
    }
    const plain = line.replace(/^\s*#{1,6}\s+/, "").replace(/^\s*>\s?/, "");
    if (lastLi && /^\s{2,}/.test(line)) { lastLi.appendChild(document.createTextNode(" ")); inline(lastLi, plain.trim(), refs); continue; }
    list = sub = lastLi = null;
    if (para) para.appendChild(el("br")); else { para = el("p"); root.appendChild(para); }
    inline(para, plain, refs);
  }
  return root;
}

// Hap etiketi: renge ek olarak ikon (✓ elinde var, + eksik) ve metin
function pill(kind, text) {
  const p = el("span", "pill " + kind);
  const icon = kind === "have" ? "✓" : kind === "miss" ? "+" : "";
  if (icon) { const i = el("span", "ic", icon); i.setAttribute("aria-hidden", "true"); p.appendChild(i); }
  p.appendChild(document.createTextNode(text));
  return p;
}

// Halka: tarifin (temel malzemeler dışında) kaç malzemesi elinde; sayılar API'deki matched/missing listelerinden
function ring(have, total) {
  const r = el("div", "ring");
  r.style.setProperty("--p", String(Math.round(100 * have / total)));
  r.setAttribute("role", "img");
  r.setAttribute("aria-label", `Elinde olan malzeme: ${have}/${total}`);
  const n = el("span", "", String(have)); n.appendChild(el("i", "", "/" + total));
  r.appendChild(n);
  return r;
}

function showEmpty() {
  const box = el("div", "empty");
  box.appendChild(el("h2", "", "Bugün ne pişirelim?"));
  box.appendChild(el("p", "", "Elindeki malzemeleri, merak ettiğin bir yemeği ya da istediğin yemek türünü yaz. " +
                              "Eksik malzemeleri ve tarifin kaynağını gösteririm; veride olmayanı uydurmam."));
  const list = el("div", "examples");
  for (const { text, icon } of EXAMPLES) {
    const b = el("button", "example");
    b.type = "button";
    b.append(lineIcon(icon), text);
    b.addEventListener("click", () => submitText(text));
    list.appendChild(b);
  }
  box.appendChild(list);
  log.replaceChildren(box);
}

function clearEmpty() { const e = log.querySelector(".empty"); if (e) e.remove(); }
function addUser(text, save = true) {
  clearEmpty(); log.appendChild(el("div", "user", text));
  if (save) remember({ type: "user", text });
}

function remember(entry) {
  chatLog.push(entry);
  try { sessionStorage.setItem(STORE, JSON.stringify({ sessionId, chatLog })); } catch (e) { /* depo dolu/kapalı: yalnız bellekte */ }
}

function forget() { chatLog = []; restoredSession = null; try { sessionStorage.removeItem(STORE); } catch (e) {} }

// Yenileme: kayıtlı konuşma yeniden çizilir; sunucudaki oturum yoksa ilk yanıtta not düşülür
function restore() {
  let saved = null;
  try { saved = JSON.parse(sessionStorage.getItem(STORE) || "null"); } catch (e) {}
  if (!saved || !saved.chatLog || !saved.chatLog.length) return false;
  sessionId = restoredSession = saved.sessionId;
  for (const h of saved.chatLog) {
    if (h.type === "user") addUser(h.text, false);
    else if (h.type === "bot") addBot(h.r, false);
  }
  chatLog = saved.chatLog;
  const last = chatLog[chatLog.length - 1];
  if (last.type === "user") addError("Sayfa yenilendiği için bu sorunun yanıtı gösterilemedi.", last.text);
  log.lastElementChild && log.lastElementChild.scrollIntoView({ block: "end" });
  return true;
}

// --- Tarif paneli: masaüstünde sağ bölge, mobilde modal alt sayfa ---
function setPanelMode() {
  if (sheetMedia.matches) { panel.setAttribute("role", "dialog"); panel.setAttribute("aria-modal", "true"); }
  else { panel.setAttribute("role", "region"); panel.removeAttribute("aria-modal"); }
}

function renderDetail(d, card) {
  const have = new Set(card.matched || []), miss = new Set(card.missing || []), assumed = new Set(card.assumed || []);
  panelBody.replaceChildren();
  panelBody.appendChild(el("h3", "", "Malzemeler"));
  let group = null, ul = null;
  for (const i of d.ingredients) {
    if (!ul || i.group !== group) {
      group = i.group;
      if (group) panelBody.appendChild(el("h4", "", group));
      ul = el("ul", "ings"); panelBody.appendChild(ul);
    }
    const li = el("li");
    const name = el("span", "", i.raw);
    if (i.optional) name.appendChild(el("span", "opt", " (isteğe bağlı)"));
    li.appendChild(name);
    if (i.canonicals.some(c => miss.has(c))) li.appendChild(pill("miss", "eksik"));
    else if (i.canonicals.some(c => have.has(c))) li.appendChild(pill("have", "elinde var"));
    else if (i.canonicals.some(c => assumed.has(c))) li.appendChild(pill("none", "evde var saydım"));
    ul.appendChild(li);
  }
  const cook = el("section", "cook");
  cook.appendChild(el("h3", "", "Pişirme bilgileri"));
  if (d.cooking_details.length) {
    const list = el("ul");
    for (const c of d.cooking_details) list.appendChild(el("li", "", `${c.text} (${c.step}. adım)`));
    cook.appendChild(list);
  } else {
    cook.appendChild(el("p", "", "Yapılışta derece ya da süre geçmiyor."));
  }
  if (d.servings == null || d.total_min == null) cook.appendChild(el("p", "", "Porsiyon ve toplam süre bilgisi kaynakta yok."));
  panelBody.appendChild(cook);
  panelBody.appendChild(el("h3", "", "Yapılışı"));
  const ol = el("ol", "steps");
  for (const s of d.steps) ol.appendChild(el("li", "", s));
  panelBody.appendChild(ol);
}

async function openPanel(card, cardEl, button) {
  if (opener && opener !== button) opener.setAttribute("aria-expanded", "false");
  if (activeCard) activeCard.classList.remove("active");
  opener = button; activeCard = cardEl;
  button.setAttribute("aria-expanded", "true");
  cardEl.classList.add("active");
  panelTitle.textContent = card.title;
  panelSrc.textContent = "Kaynak: " + card.id;
  panelBody.replaceChildren(el("p", "status-line", "Tarif yükleniyor…"));
  current = null; tools.hidden = true; toolStatus.textContent = "";
  panelBody.scrollTop = 0;
  setPanelMode();
  app.classList.add("panel-open");
  panelTitle.focus();
  const token = ++loadToken;
  try {
    const res = await fetch("/api/recipes/" + encodeURIComponent(card.id));
    if (!res.ok) throw new Error(String(res.status));
    const d = await res.json();
    if (token === loadToken) { renderDetail(d, card); current = d; tools.hidden = false; }
  } catch (e) {
    if (token === loadToken) panelBody.replaceChildren(el("div", "note error", "Tarif yüklenemedi. \"Nasıl yapılır\" düğmesine tekrar basarak yeniden deneyebilirsin."));
  }
}

function closePanel() {
  if (!app.classList.contains("panel-open")) return;
  app.classList.remove("panel-open");
  if (activeCard) activeCard.classList.remove("active");
  if (opener) { opener.setAttribute("aria-expanded", "false"); if (opener.isConnected) opener.focus(); }
  activeCard = null;
}

panelClose.addEventListener("click", closePanel);
scrim.addEventListener("click", closePanel);
document.addEventListener("keydown", (ev) => {
  if (!app.classList.contains("panel-open")) return;
  if (ev.key === "Escape") { ev.preventDefault(); closePanel(); return; }
  // alt sayfa açıkken (modal) odak sayfanın içinde döner
  if (ev.key === "Tab" && sheetMedia.matches) {
    const items = [panelTitle, ...tools.querySelectorAll("button"), panelBody, panelClose].filter(e => !e.closest("[hidden]"));
    const i = items.indexOf(document.activeElement);
    ev.preventDefault();
    items[(i + (ev.shiftKey ? items.length - 1 : 1)) % items.length].focus();
  }
});
sheetMedia.addEventListener("change", setPanelMode);

// --- Yanıtlar ---
// Şerit: sunucunun aramada uyguladığı süzgeç (yanıttaki have/excluded); grup dışlaması tek çip, × ile tümü çıkar
function renderStrip(have, excluded) {
  strip.replaceChildren();
  const rows = [["Elimde var", "have", have.map(h => ({ label: h, items: [h] }))],
                ["İstemiyorum", "excl", excluded]];
  for (const [title, kind, chips] of rows) {
    if (!chips.length) continue;
    const row = el("div", "row");
    row.appendChild(el("span", "label", title));
    for (const c of chips) {
      const chip = el("span", "chip " + kind, c.items.length > 1 ? `${c.label} (${c.items.length})` : c.label);
      if (c.items.length > 1) chip.title = c.items.join(", ");
      const x = el("button", "", "×");
      x.type = "button";
      x.setAttribute("aria-label", kind === "have" ? `${c.label} malzemesini çıkar`
        : `${c.label} dışlamasını kaldır` + (c.items.length > 1 ? ` (${c.items.length} malzeme)` : ""));
      x.addEventListener("click", () => removeChip(kind === "have" ? "have" : "excluded", c.label, chip));
      chip.appendChild(x);
      row.appendChild(chip);
    }
    strip.appendChild(row);
  }
  strip.hidden = !strip.children.length;
}

async function removeChip(kind, label, chipEl) {
  if (busy || !sessionId) return;
  const mine = convo;
  busy = true; send.disabled = true;
  chipEl.classList.add("leaving");  // başarılı yanıt şeridi yeniden çizer; başarısızsa çip eski hâline döner
  const loading = addLoading();
  try {
    const res = await fetch("/api/session/filter/remove", { method: "POST", headers: { "Content-Type": "application/json" },
                                                            body: JSON.stringify({ session_id: sessionId, kind, label }) });
    if (mine !== convo) return;
    loading.remove();
    if (res.status === 404) { renderStrip([], []); addError("Oturum sona ermiş; şerit temizlendi. Yeni bir soru yazabilirsin."); return; }
    if (!res.ok) { chipEl.classList.remove("leaving"); addError("Şerit güncellenemedi. Tekrar dene."); return; }
    addBot({ ...(await res.json()), refresh: true });
  } catch (e) {
    if (mine !== convo) return;
    loading.remove();
    chipEl.classList.remove("leaving");
    addError("Sunucuya ulaşılamadı; şerit değişmedi.");
  } finally {
    if (mine === convo) { busy = false; send.disabled = false; input.focus(); }
  }
}

function addBot(r, save = true) {
  renderStrip(r.have || [], r.excluded || []);
  const box = el("article", save ? "bot fresh" : "bot");
  box.setAttribute("aria-label", "Asistanın yanıtı");
  // şeritten çıkarma listeyi bilerek LLM'siz yeniler: 'LLM bozuldu' gibi okunmasın
  if (r.refresh) box.appendChild(el("span", "badge", "Liste güncellendi"));
  else if (r.mode === "kural") box.appendChild(el("span", "badge", "LLM'siz mod"));
  const answerAt = box.appendChild(el("div"));
  const refs = new Map();  // tarif kimliği -> yanıt metnindeki Kaynak düğmesini üreten işlev
  if (r.recipes && r.recipes.length) {
    const cards = el("div", "cards");
    for (const [i, c] of r.recipes.entries()) {
      const card = el("section", "card");
      card.style.animationDelay = `${Math.min(i, 3) * 60}ms`;  // sırayla belirme, toplam en çok 380 ms
      if (c.missing && c.matched && c.matched.length) card.appendChild(ring(c.matched.length, c.matched.length + c.missing.length));
      card.appendChild(el("h3", "", c.title));
      const pills = el("div", "pills");
      if (c.matched && c.matched.length) {
        const row = el("div", "row"); row.appendChild(el("span", "label", "Elinde var"));
        for (const m of c.matched) row.appendChild(pill("have", m));
        pills.appendChild(row);
      }
      if (c.missing) {
        const row = el("div", "row"); row.appendChild(el("span", "label", "Eksik"));
        if (c.missing.length) for (const m of c.missing) row.appendChild(pill("miss", m));
        else row.appendChild(pill("none", "yok"));
        pills.appendChild(row);
        if (c.assumed && c.assumed.length) pills.appendChild(el("div", "assumed", "Evde var saydım: " + c.assumed.join(", ")));
      }
      if (c.warning) pills.appendChild(el("div", "warning", c.warning));
      if (pills.children.length) card.appendChild(pills);
      const foot = el("div", "card-foot");
      foot.appendChild(el("span", "src", "Kaynak: " + c.id));
      const how = el("button", "how-btn", "Nasıl yapılır");
      how.type = "button";
      how.setAttribute("aria-expanded", "false");
      how.setAttribute("aria-controls", "panel");
      how.addEventListener("click", () => openPanel(c, card, how));
      foot.appendChild(how);
      refs.set(c.id, () => {
        const cite = el("button", "cite", "Kaynak");
        cite.type = "button";
        cite.setAttribute("aria-label", `Kaynak: ${c.title} tarifini aç`);
        cite.setAttribute("aria-expanded", "false");
        cite.setAttribute("aria-controls", "panel");
        cite.addEventListener("click", () => openPanel(c, card, cite));
        return cite;
      });
      card.appendChild(foot);
      cards.appendChild(card);
    }
    box.appendChild(cards);
  }
  answerAt.replaceWith(renderAnswer(r.answer || "", refs));
  for (const n of r.notes || []) box.appendChild(el("div", "note", n.replace(/^Not:\s*/, "")));
  log.appendChild(box);
  if (save) {
    remember({ type: "bot", r });
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;  // 'hareketi azalt' açıksa anlık kaydır
    const asked = box.previousElementSibling;  // soru da görünür kalsın diye varsa ona kaydırılır
    (asked && asked.classList.contains("user") ? asked : box).scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
  }
}

function addLoading() {
  const l = el("div", "loading");
  l.setAttribute("role", "status");
  const d = el("span", "dots"); d.append(el("span"), el("span"), el("span"));
  l.append(d, el("span", "", "Tariflere bakıyorum…"));
  log.appendChild(l);
  l.scrollIntoView({ block: "end" });
  return l;
}

function addError(text, retryText) {
  const n = el("div", "note error", text);
  if (retryText) {
    const b = el("button", "retry", "Tekrar gönder");
    b.type = "button";
    b.addEventListener("click", () => { if (!busy) { n.remove(); submitText(retryText); } });
    n.appendChild(b);
  }
  log.appendChild(n);
  n.scrollIntoView({ block: "end" });
}

function updateCounter() {
  const n = input.value.length;
  counter.textContent = n > MAX ? `${n}/${MAX}: mesaj çok uzun, ${n - MAX} karakter kısalt.` : n > MAX - 100 ? `${n}/${MAX}` : "";
  counter.classList.toggle("over", n > MAX);
}

// Tek gönderim yolu (Enter, düğme, örnek soru, tekrar gönder): yanıt beklenirken ikinci istek gitmez
async function submitText(raw) {
  const text = raw.trim();
  if (!text || busy) return;
  if (text.length > MAX) { updateCounter(); input.focus(); return; }
  const mine = convo;
  busy = true; send.disabled = true;
  addUser(text);
  if (input.value.trim() === text) input.value = "";
  updateCounter();
  const loading = addLoading();
  try {
    const res = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" },
                                           body: JSON.stringify({ session_id: sessionId, message: text }) });
    if (mine !== convo) return;  // bu arada yeni sohbet başladı: eski yanıt gösterilmez
    loading.remove();
    if (!res.ok) { failed({ 422: "Mesaj 1–500 karakter olmalı.", 429: "Çok hızlı mesaj gönderdin. Bir dakika bekleyip yeniden dene." }[res.status]
                          || "Yanıt alınamadı.", text); return; }
    const r = await res.json();
    const expired = restoredSession && r.session_id !== restoredSession;
    restoredSession = null;
    sessionId = r.session_id;
    if (expired) log.appendChild(el("div", "note", "Önceki konuşmanın sunucudaki oturumu sona ermiş; yukarıdaki mesajlar " +
                                                    "görünüyor ama bu soru onlara bağlı değil (yeni oturum)."));
    addBot(r);
  } catch (e) {
    if (mine !== convo) return;
    loading.remove();
    failed("Sunucuya ulaşılamadı. Sunucunun çalıştığını kontrol et.", text);
  } finally {
    if (mine === convo) { busy = false; send.disabled = false; input.focus(); }  // eski sohbetin isteği kilidi açmaz
  }
}

// Başarısız istek: soru kaybolmaz (kutu boşsa geri gelir; kullanıcı yeni metin yazdıysa üzerine yazılmaz)
function failed(msg, text) {
  if (!input.value.trim()) { input.value = text; updateCounter(); }
  addError(msg, text);
}

form.addEventListener("submit", (ev) => { ev.preventDefault(); submitText(input.value); });
input.addEventListener("input", updateCounter);

input.addEventListener("keydown", (ev) => {
  if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); form.requestSubmit(); }
});

document.getElementById("reset").addEventListener("click", async () => {
  const old = sessionId;
  convo++; sessionId = null;  // eski oturumun bağlamı ve bekleyen yanıtı yeni sohbete taşınmaz
  forget();
  renderStrip([], []);
  busy = false; send.disabled = false;
  closePanel();
  opener = null;
  showEmpty();
  input.focus();
  if (old) {
    try {
      const res = await fetch("/api/session/reset", { method: "POST", headers: { "Content-Type": "application/json" },
                                                      body: JSON.stringify({ session_id: old }) });
      if (!res.ok) throw new Error(String(res.status));
    } catch (e) {
      addError("Sunucuya ulaşılamadı; yeni sohbet bu sayfada başladı. Eski konuşma bir sonraki mesaja taşınmaz.");
    }
  }
});

// Kopyala: ad, malzemeler, adımlar, kaynak (düz metin)
function recipeText(d) {
  const ings = d.ingredients.map(i => "- " + i.raw + (i.optional ? " (isteğe bağlı)" : ""));
  const steps = d.steps.map((t, i) => `${i + 1}. ${t}`);
  return [d.title, "", "Malzemeler", ...ings, "", "Yapılışı", ...steps, "", "Kaynak: " + d.id].join("\n");
}

document.getElementById("copy").addEventListener("click", async () => {
  if (!current) return;
  try {
    await navigator.clipboard.writeText(recipeText(current));
    toolStatus.textContent = "Kopyalandı.";
    toolStatus.classList.remove("flash"); void toolStatus.offsetWidth; toolStatus.classList.add("flash");  // her kopyada yeniden oynar
  } catch (e) {
    toolStatus.textContent = "Kopyalanamadı (tarayıcı izin vermedi). Metni seçip kopyalayabilirsin.";
  }
});
document.getElementById("print").addEventListener("click", () => window.print());

// Görünüm: sayfa her zaman açık renk başlar; ay düğmesi koyu görünümü açar ve seçim bu tarayıcıda hatırlanır
const theme = document.getElementById("theme"), root = document.documentElement;
function showTheme() { theme.setAttribute("aria-pressed", String(root.classList.contains("night"))); }
theme.addEventListener("click", () => {
  const night = root.classList.toggle("night");
  try { localStorage.setItem("tarif-gorunum", night ? "koyu" : "acik"); } catch (e) { /* depo kapalı: yalnız bu sayfada */ }
  showTheme();
});
showTheme();

// Arka plan hareketi: seçim yoksa işletim sisteminin 'hareketi azalt' ayarı geçerli, varsa seçim (html.moving; sahne ve yedek resimler izler)
const motion = document.getElementById("motion"), calm = matchMedia("(prefers-reduced-motion: reduce)");
let motionChoice = null;
try { motionChoice = localStorage.getItem("tarif-hareket"); } catch (e) { /* depo kapalı: yalnız bu sayfada */ }
function showMotion() {
  const on = motionChoice ? motionChoice === "acik" : !calm.matches;
  root.classList.toggle("moving", on);
  motion.title = on ? "Arka plan hareketini durdur" : "Arka plan hareketini başlat";
  motion.setAttribute("aria-label", motion.title);
}
motion.addEventListener("click", () => {
  motionChoice = root.classList.contains("moving") ? "kapali" : "acik";
  try { localStorage.setItem("tarif-hareket", motionChoice); } catch (e) { /* depo kapalı: yalnız bu sayfada */ }
  showMotion();
});
calm.addEventListener("change", showMotion);
showMotion();

setPanelMode();
if (!restore()) showEmpty();
