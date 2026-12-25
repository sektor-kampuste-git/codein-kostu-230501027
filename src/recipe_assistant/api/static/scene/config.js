/**
 * Arka plan mutfağının bütün ayarları.
 *
 * Nesneler süs içindir: hız, genlik ve opaklık bilinçli olarak düşük tutulur.
 * Dalga ayarları [genlik, hız] biçimindedir; genlik konumda piksel, dönüşte radyandır.
 */
export const SCENE = {
  speed: .5,            // bütün boşta hareketlerin ortak çarpanı
  parallax: 6,          // fareyle kayma (piksel)
  lean: .07,            // fareyle eğilme (radyan)
  damping: 3,           // büyüdükçe fareye daha çabuk uyar
  enter: {shift: 150, turn: .5, seconds: 1.4, gap: .16, settled: 2.2},
  maxPixelRatio: 2,
  idleFps: 60,
  chatFps: 30,
};

export const LIGHT = {
  hdr: 'studio.hdr', environment: 1.1, environmentTurn: 4.3, exposure: 1,
  key: {color: '#fff1e0', power: 1.5, from: [-420, 760, 1000]},
  rim: {color: '#ffffff', power: .7, from: [600, 300, -500]},
  shadow: {day: .13, night: .45, blur: 16, size: 768},
};

/** place(ekran) nesnenin sayfadaki yerini [x, y, ölçek] olarak piksel cinsinden verir; null ise çizilmez. */
export const ITEMS = [
  {
    name: 'pot', file: 'pot.glb', pose: [.36, .5, 0], depth: 1, aside: [-70, 46],
    place: ({W, H, m, k, phone}) => phone ? [66, H - 54, 56] : [m * .43, H - 128 * k, 116 * k],
    float: [5, .61], drift: [12, .4], turn: {x: [.04, .55], y: [.2, .42], z: [.03, .7]}, phase: 2,
    parts: {lid: {rest: [.16, .30, 0], tilt: [.05, 0, -.13], float: [.03, .8], sway: [.025, .55], phase: 1}},
  },
  {
    name: 'pan', file: 'pan.glb', pose: [.72, -.5, .02], depth: .7, aside: [70, -20], center: [.35, .2, 0],
    place: ({W, m, k, phone}) => phone ? [W - 30, 108, 46] : [W - m * .40, 232 * k ** .5, 84 * k],
    float: [4.5, .67], drift: [12, .37], turn: {x: [.04, .5], y: [.13, .37], z: [.03, .61]}, phase: 4,
  },
  {
    name: 'spoon', file: 'spoon.glb', pose: [.1, .4, -.5], depth: .85, aside: [-70, -16],
    place: ({m, k, phone}) => phone ? null : [m * .44, 292 * k ** .3, 72 * k],
    float: [5, .79], drift: [10, .33], turn: {x: [.06, .7], y: [.3, .5], z: [.06, .55]}, phase: 8,
  },
  {
    name: 'cezve', file: 'cezve.glb', pose: [.4, -.35, 0], depth: .9, aside: [64, 40], center: [.35, .62, 0],
    place: ({W, H, m, k, phone}) => phone ? [W - 40, H - 58, 50] : [W - m * .44, H - 118 * k, 96 * k],
    float: [5, .73], drift: [11, .43], turn: {x: [.04, .6], y: [.18, .45], z: [.035, .8]}, phase: 6,
  },
  {
    name: 'whisk', file: 'whisk.glb', pose: [.1, .3, .5], depth: .6, aside: [40, 190], center: [0, 0, 0],
    place: ({W, H, k, phone}) => phone || W < 1240 ? null : [W * .7, H - 4, 60 * k],
    float: [4, .85], drift: [8, .35], turn: {x: [.03, .5], y: [.25, .3], z: [.04, .6]}, phase: 10,
  },
];
