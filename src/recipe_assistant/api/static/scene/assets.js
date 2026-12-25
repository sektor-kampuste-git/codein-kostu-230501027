/** Model ve ışık dosyalarını yükler. */
import {GLTFLoader, HDRLoader, Group, Box3, Vector3} from '../vendor/three.min.js';

/**
 * Bir modeli ortalanmış bir grup içinde döndürür.
 *
 * Kapak gibi ayrı oynayan parçalar kendi grubuna alınır; böylece dosyadaki
 * sıkıştırma dönüşümü bozulmadan hareket ettirilebilir.
 */
export async function loadModel(base, item) {
  const {scene} = await new GLTFLoader().loadAsync(base + item.file), root = new Group(), parts = {};
  root.add(scene); scene.updateMatrixWorld(true);
  const middle = item.center ? new Vector3(...item.center) : new Box3().setFromObject(scene).getCenter(new Vector3());
  for (const name of Object.keys(item.parts ?? {})) {
    const mesh = scene.getObjectByName(name), holder = new Group();
    scene.add(holder); holder.add(mesh); parts[name] = holder;
  }
  scene.position.sub(middle);
  return {root, parts};
}

export const loadLight = (base, file) => new HDRLoader().loadAsync(base + file);
