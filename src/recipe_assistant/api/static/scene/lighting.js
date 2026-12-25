/** Stüdyo yansıması, ana ışık, kenar ışığı ve arkadaki yumuşak gölge. */
import {DirectionalLight, EquirectangularReflectionMapping, Mesh, PlaneGeometry, PMREMGenerator, ShadowMaterial} from '../vendor/three.min.js';
import {LIGHT} from './config.js';

export function light(scene, renderer, hdr) {
  const filter = new PMREMGenerator(renderer);
  hdr.mapping = EquirectangularReflectionMapping;
  scene.environment = filter.fromEquirectangular(hdr).texture; hdr.dispose(); filter.dispose();
  scene.environmentIntensity = LIGHT.environment; scene.environmentRotation.set(0, LIGHT.environmentTurn, 0);

  const key = new DirectionalLight(LIGHT.key.color, LIGHT.key.power), rim = new DirectionalLight(LIGHT.rim.color, LIGHT.rim.power), {shadow} = key;
  key.position.set(...LIGHT.key.from); rim.position.set(...LIGHT.rim.from); key.castShadow = true;
  shadow.mapSize.set(LIGHT.shadow.size, LIGHT.shadow.size); shadow.radius = LIGHT.shadow.blur; shadow.blurSamples = 25; shadow.bias = -.0006; shadow.normalBias = 1.2;
  const wall = new Mesh(new PlaneGeometry(1, 1), new ShadowMaterial({color: '#3a2417', opacity: LIGHT.shadow.day, depthWrite: false}));
  wall.position.z = -95; wall.receiveShadow = true; wall.renderOrder = -1;
  scene.add(key, key.target, rim, wall);

  return {
    fit(W, H) {
      const c = shadow.camera, r = Math.max(W, H) * .62;
      Object.assign(c, {left: -r, right: r, top: r, bottom: -r, near: 100, far: 2600}); c.updateProjectionMatrix(); wall.scale.set(W * 1.6, H * 1.6, 1);
    },
    night(on) { wall.material.opacity = on ? LIGHT.shadow.night : LIGHT.shadow.day; },
    dropShadows() { key.castShadow = false; },
  };
}
