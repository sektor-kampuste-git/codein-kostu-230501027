/** Boşta hareket, giriş ve fareye uyum. Hepsi zamanın fonksiyonudur; döngüde sıçrama olmaz. */
import {MathUtils} from '../vendor/three.min.js';
import {SCENE} from './config.js';

const wave = ([size, rate], t, phase) => size * Math.sin(t * rate + phase);
export const settle = (from, to, dt, rate = SCENE.damping) => MathUtils.damp(from, to, rate, dt);

/** Nesneyi t anındaki yerine koyar. state: {W, H, away, talk, px, py}. */
export function move(item, order, t, state) {
  const {holder, body, parts, spot} = item, [x, y, size] = spot, {W, H, away, talk, px, py} = state, s = t * SCENE.speed, p = item.phase, side = x < W / 2 ? -1 : 1;
  const left = (1 - MathUtils.clamp((t - order * SCENE.enter.gap) / SCENE.enter.seconds, 0, 1)) ** 4;
  holder.position.set(x - W / 2 + item.aside[0] * away + side * left * SCENE.enter.shift + px * SCENE.parallax * item.depth, H / 2 - y - item.aside[1] * talk + wave(item.float, s, p) - py * SCENE.parallax * item.depth, wave(item.drift, s, p));
  holder.rotation.set(py * SCENE.lean, px * SCENE.lean * 1.4 + side * left * SCENE.enter.turn, 0); holder.scale.setScalar(size);
  body.rotation.set(item.pose[0] + wave(item.turn.x, s, p), item.pose[1] + wave(item.turn.y, s, p * .7), item.pose[2] + wave(item.turn.z, s, p * 1.3));
  for (const [name, part] of Object.entries(item.partMoves ?? {})) {
    const o = parts[name], [a, b, c] = part.rest, [ta, tb, tc] = part.tilt;
    o.position.set(a, b + wave(part.float, s, part.phase), c); o.rotation.set(ta + wave(part.sway, s, part.phase), tb, tc + wave(part.sway, s, part.phase * 2));
  }
}
