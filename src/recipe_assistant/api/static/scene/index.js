/**
 * Sayfanın arkasındaki canlı mutfak.
 *
 * Sahne sayfanın durumunu yalnızca sınıflardan okur: .empty ve .panel-open (yerleşim),
 * html.night (koyu görünüm), html.moving (hareket açık; düğmesi chat.js'te). Arayüz koduna
 * bağlı değildir. Yüklenemezse index.html durağan resimleri gösterir.
 */
import {Group, NeutralToneMapping, PerspectiveCamera, Scene, VSMShadowMap, WebGLRenderer} from '../vendor/three.min.js';
import {loadLight, loadModel} from './assets.js';
import {ITEMS, LIGHT, SCENE} from './config.js';
import {light} from './lighting.js';
import {dress} from './materials.js';
import {move, settle} from './motion.js';

const has = selector => !!document.querySelector(selector);

/** Modelleri yükler, ilk kareyi çizer ve html.moving sınıfını izlemeye başlar. */
export async function start(canvas, base = '/static/assets3d/') {
  const renderer = new WebGLRenderer({canvas, alpha: true, antialias: true, powerPreference: 'low-power'});
  Object.assign(renderer, {toneMapping: NeutralToneMapping, toneMappingExposure: LIGHT.exposure}); renderer.shadowMap.enabled = true; renderer.shadowMap.type = VSMShadowMap;
  const scene = new Scene(), camera = new PerspectiveCamera(26, 1, 10, 9000);
  const [hdr, ...models] = await Promise.all([loadLight(base, LIGHT.hdr), ...ITEMS.map(item => loadModel(base, item))]);
  const lamps = light(scene, renderer, hdr);
  const shown = ITEMS.map((item, i) => {
    const holder = new Group(), {root, parts} = models[i]; dress(root); holder.add(root); scene.add(holder);
    return {...item, holder, body: root, parts, partMoves: item.parts, spot: null};
  });

  const state = {W: 0, H: 0, away: 0, talk: 0, wide: 0, px: 0, py: 0};
  let quality = SCENE.maxPixelRatio, targetX = 0, targetY = 0, time = 0, last = 0, slow = 0, request = 0, queued = 0;

  function resize() {
    const W = state.W = innerWidth, H = state.H = innerHeight, phone = W <= 640, m = Math.max(150, (W - 940) / 2), k = Math.min(1.35, Math.max(.62, m / 250)) * .82;
    renderer.setPixelRatio(Math.min(Math.max(devicePixelRatio, 1.5), quality)); renderer.setSize(W, H, false);
    camera.aspect = W / H; camera.position.z = H / 2 / Math.tan(camera.fov * Math.PI / 360); camera.updateProjectionMatrix(); lamps.fit(W, H);
    for (const item of shown) { item.spot = item.place({W, H, m, k, phone}); item.holder.visible = !!item.spot; }
  }

  function draw(t, dt = 1 / 60) {
    state.talk = settle(state.talk, has('.empty') ? 0 : 1, dt); state.wide = settle(state.wide, has('.panel-open') ? 1 : 0, dt); state.away = state.talk * (1 + state.wide * 1.5);
    state.px = settle(state.px, targetX, dt); state.py = settle(state.py, targetY, dt);
    lamps.night(document.documentElement.classList.contains('night'));
    shown.forEach((item, i) => item.spot && move(item, i, t, state)); renderer.render(scene, camera);
  }

  /** Bilgisayar zorlanıyorsa önce çözünürlük, sonra gölge düşer. */
  function relax(gap) {
    slow = gap > .034 && state.talk < .5 ? slow + 1 : Math.max(0, slow - 1);
    if (slow <= 50) return;
    slow = 0; if (quality > 1) { quality = quality > 1.5 ? 1.5 : 1; resize(); } else lamps.dropShadows();
  }
  function loop(now) {
    request = requestAnimationFrame(loop); const gap = (now - last) / 1000;
    if (document.hidden) { last = now; return; }
    if (gap < .94 / (state.talk > .5 ? SCENE.chatFps : SCENE.idleFps)) return;
    last = now; const dt = Math.min(gap, .05); time += dt; draw(time, dt); relax(gap);
  }
  /** Giriş bitmiş tek kare; fareye uyum olduğu yerde kalır, yoksa durdurunca nesneler sıçrar. */
  const still = () => { targetX = state.px; targetY = state.py; draw(time = Math.max(time, SCENE.enter.settled), 10); };

  /** Hareket açıksa döngü çalışır; kapalıysa durur ve sayfa her değiştiğinde tek kare çizilir. */
  function follow() {
    if (has('html.moving')) { if (!request) { last = performance.now(); request = requestAnimationFrame(loop); } return; }
    cancelAnimationFrame(request); request = 0;
    if (!queued) queued = requestAnimationFrame(() => { queued = 0; still(); });
  }

  addEventListener('resize', () => { resize(); if (!request) still(); });
  addEventListener('pointermove', e => { targetX = e.clientX / state.W * 2 - 1; targetY = e.clientY / state.H * 2 - 1; }, {passive: true});
  new MutationObserver(follow).observe(document.documentElement, {subtree: true, childList: true, attributeFilter: ['class']});
  resize(); draw(0, 10); follow();
}
