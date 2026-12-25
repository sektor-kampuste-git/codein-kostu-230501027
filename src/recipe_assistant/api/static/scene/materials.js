/** Modellerin dokulu malzemelerini fiziksel ayarlarla tamamlar. */
import {MeshPhysicalMaterial, DoubleSide, FrontSide} from '../vendor/three.min.js';

/** GLB içindeki malzeme adlarına göre ek ayarlar; renk, pürüz ve metal değerleri dokulardan gelir. */
const LOOK = {
  enamel: {clearcoat: 1, clearcoatRoughness: .05},
  steel: {anisotropy: .6, envMapIntensity: 1.1},   // fırçalanmış yüzey: çevre boyunca uzayan parlama
  polish: {envMapIntensity: 1.1},
  wood: {clearcoat: .22, clearcoatRoughness: .32},
  skin: {clearcoat: .7, clearcoatRoughness: .1},
  soft: {side: DoubleSide},
};
const made = new Map();

function finish(source) {
  const maps = {map: source.map, normalMap: source.normalMap, roughnessMap: source.roughnessMap, metalnessMap: source.metalnessMap, aoMap: source.aoMap ?? source.roughnessMap};
  const material = new MeshPhysicalMaterial({...maps, roughness: 1, metalness: source.metalnessMap ? 1 : 0, side: FrontSide, ...LOOK[source.name]});
  material.name = source.name; material.normalScale.copy(source.normalScale);
  for (const texture of Object.values(maps)) if (texture) texture.anisotropy = 4;
  return material;
}

export function dress(root) {
  root.traverse(mesh => {
    if (!mesh.isMesh) return;
    if (!made.has(mesh.material)) made.set(mesh.material, finish(mesh.material));
    mesh.material = made.get(mesh.material); mesh.castShadow = mesh.receiveShadow = true;
  });
}
