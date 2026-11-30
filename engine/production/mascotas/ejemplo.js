// Pip 2.5D, la mascota de EJEMPLO del motor: bola de vinilo turquesa con antena de bombilla, patitas y brazos de goma.
// Va DESPUÉS de rig.js (ejemplo.py: js()) y usa sus primitivas 2.5D: rigAislarDefs, rigSpringStep, rigSolveIK2,
// rigTaperedLimb, rigEvalAudio y rigParpadeo (y compileLinea/evalLineaFast, que usa capa.py al hornear).
//
// Coordenadas locales: el suelo entre los pies es (0,0) y la y crece hacia abajo. La esfera tiene centro (0,-245) y
// radio 170 (de y -415 a -75); la bombilla de la antena llega a y≈-515. Hombros a los lados de la esfera (±157,-225).
//
//   const pip = crearMascota(document.querySelector('.mascota'));   // el <g> que devuelve ejemplo.svg()
//   pip.pose({x: 540, y: 1430, t, ...ex('asombro')});               // una vez por fotograma (modo directo)
//   pip.pose(p, horneado, audio);                                  // con muelles y voz (lo hace capa.py solo)
//
// Para crear tu muñeco: copia este archivo y ejemplo.py, cambia el dibujo y ajusta a su tamaño las constantes PP_*,
// MASCOTA_BASE y las manos de cada expresión. Los NOMBRES de las expresiones los usan las piezas
// (presentador.lineas[].expr): mantenlos y añade los propios de tu muñeco.

const PP_OUT = '#1d1b2e';
const PP_CY = -245, PP_R = 170, PP_RF = 166;          // esfera: centro, radio del contorno y de la cara proyectada
const PP_HOMBRO = { u: 1.2, v: 0.12 };                 // hombros sobre la esfera (ángulos)
const PP_BRAZO = { L1: 80, L2: 74, alcance: 230, estira: 1.5, rS: 22, rE: 18, rW: 15, codo: [0.32, 1] };  // codo: hacia dónde dobla (fuera, abajo)
const PP_PATA = { cadera: [56, -102], L1: 44, L2: 42, rS: 20, rE: 17, rW: 15 };
const PP_OJO = { u: 0.36, v: -0.27, rx: 36, ry: 41 };  // posición en la esfera y tamaño
const PP_BOCA_UV = { u: 0, v: 0.26, escala: 1.65 };   // grande: en la esquina se ve pequeña
const PP_MANO = 1.25;                                  // escala de los guantes
const PP_ANTENA = { v: -1.2, largo: 86 };

// --- guantes: la muñeca en el origen. Los de PP_RECTOS van de pie (dedos arriba); el resto apunta hacia +x.
function ppGuantes(p) {
  const g = `fill="url(#${p}g-guante)"`, c = `fill="url(#${p}g-puno)"`;
  const punoX = `<rect x="-10" y="-14" width="16" height="28" rx="7" ${c}/>`;      // puño del guante, mano tumbada
  const punoY = `<rect x="-15" y="-6" width="30" height="16" rx="7" ${c}/>`;       // puño del guante, mano de pie
  const nudillos = '<path d="M30,-9 Q36,-6 36,-1 M30,6 Q36,8 34,13" fill="none" stroke-width="2.6" opacity="0.6"/>';
  const dedo = (x, y, w, h, rot, cx, cy) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${Math.min(w, h) / 2}" transform="rotate(${rot} ${cx} ${cy})" ${g}/>`;
  return {
    abierta: [-38, -13, 12, 37].map(a => dedo(30, -6.5, 30, 13, a, 22, 0)).join('')
      + `<ellipse cx="22" cy="0" rx="22" ry="20" ${g}/><ellipse cx="11" cy="-19" rx="8.5" ry="13" transform="rotate(-58 11 -19)" ${g}/>`
      + '<ellipse cx="18" cy="-6" rx="9" ry="5" fill="#ffffff" stroke="none" opacity="0.8"/>' + punoX,
    puno: `<circle cx="20" cy="0" r="20" ${g}/>` + nudillos
      + '<path d="M10,-12 Q20,-16 28,-10" fill="none" stroke-width="2.6" opacity="0.6"/>'
      + '<ellipse cx="15" cy="-7" rx="8" ry="4.5" fill="#ffffff" stroke="none" opacity="0.8"/>' + punoX,
    indice: dedo(24, -15, 40, 13, 0, 24, -8) + `<circle cx="18" cy="4" r="18" ${g}/>`
      + `<ellipse cx="18" cy="-14" rx="10" ry="6" transform="rotate(-20 18 -14)" ${g}/>`
      + '<path d="M28,10 Q33,13 31,18" fill="none" stroke-width="2.6" opacity="0.6"/>'
      + '<ellipse cx="13" cy="-2" rx="7" ry="4" fill="#ffffff" stroke="none" opacity="0.8"/>' + punoX,
    pulgar: `<rect x="-8" y="-70" width="16" height="40" rx="8" ${g}/><ellipse cx="0" cy="-24" rx="21" ry="19" ${g}/>`
      + '<path d="M12,-34 Q20,-30 19,-24 M12,-20 Q19,-16 17,-11" fill="none" stroke-width="2.6" opacity="0.6"/>'
      + '<ellipse cx="-7" cy="-30" rx="7" ry="4" fill="#ffffff" stroke="none" opacity="0.8"/>' + punoY,
    palma: dedo(-21, -84, 11, 36, -8, -15, -50) + dedo(-9, -90, 11, 40, -2, -4, -52) + dedo(3, -88, 11, 38, 3, 8, -52)
      + dedo(14, -80, 10, 32, 10, 19, -50) + `<rect x="-24" y="-56" width="48" height="50" rx="18" ${g}/>`
      + `<ellipse cx="-29" cy="-26" rx="8" ry="15" transform="rotate(-30 -29 -26)" ${g}/>`
      + '<path d="M-10,-28 Q0,-20 10,-28" fill="none" stroke-width="2.6" opacity="0.5"/>' + punoY,
    movil: `<rect x="-21" y="-104" width="42" height="74" rx="8" fill="#232733"/>`
      + `<rect x="-16" y="-97" width="32" height="56" rx="4" fill="url(#${p}g-pantalla)" stroke="none"/>`
      + '<rect x="-7" y="-93" width="14" height="4" rx="2" fill="#232733" stroke="none"/>'
      + '<circle cx="0" cy="-72" r="7" fill="#ff6f61" stroke="none"/><path d="M-9,-58 L9,-58 M-9,-51 L5,-51" stroke="#ffffff" stroke-width="3" opacity="0.8"/>'
      + `<ellipse cx="0" cy="-24" rx="21" ry="19" ${g}/>` + '<path d="M-12,-36 L12,-36" fill="none" stroke-width="2.6" opacity="0.6"/>' + punoY,
    lupa: '<path d="M0,-26 L-14,-62" fill="none" stroke="#7a4a26" stroke-width="12" stroke-linecap="round"/>'
      + '<path d="M0,-26 L-14,-62" fill="none" stroke="#b0784a" stroke-width="5" stroke-linecap="round" opacity="0.7"/>'
      + `<circle cx="-24" cy="-94" r="32" fill="url(#${p}g-cristal)" stroke="#2b2f3a" stroke-width="8"/>`
      + '<path d="M-40,-106 Q-32,-118 -18,-116" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>'
      + `<ellipse cx="0" cy="-22" rx="21" ry="19" ${g}/>` + punoY,
  };
}
const PP_RECTOS = new Set(['pulgar', 'palma', 'movil', 'lupa']);

// --- boca paramétrica: cada forma son números (no dibujos), así se interpola de una a otra con muelles.
// w medio ancho · h apertura · up/lo labio de arriba y de abajo · round redondez (O) · smile comisuras arriba
// teeth dientes · tongue lengua · aprieta dientes apretados · fuera lengua fuera · skew boca torcida
const PP_BOCA = {
  X:       { w: 24, h: 0,  up: 3,  lo: 5,  round: 0,    smile: 5,  teeth: 0,    tongue: 0,    aprieta: 0, fuera: 0, skew: 0 },
  A:       { w: 20, h: 0.5, up: 1, lo: 1.5, round: 0,   smile: 1,  teeth: 0,    tongue: 0,    aprieta: 0, fuera: 0, skew: 0 },
  B:       { w: 25, h: 12, up: -2, lo: 12, round: 0.05, smile: 3,  teeth: 0.9,  tongue: 0.25, aprieta: 0, fuera: 0, skew: 0 },
  C:       { w: 28, h: 22, up: -4, lo: 22, round: 0.12, smile: 3,  teeth: 0.75, tongue: 0.65, aprieta: 0, fuera: 0, skew: 0 },
  D:       { w: 31, h: 34, up: -6, lo: 34, round: 0.2,  smile: 2,  teeth: 0.7,  tongue: 0.95, aprieta: 0, fuera: 0, skew: 0 },
  E:       { w: 18, h: 28, up: -6, lo: 28, round: 0.9,  smile: 0,  teeth: 0.1,  tongue: 0.5,  aprieta: 0, fuera: 0, skew: 0 },
  F:       { w: 12, h: 16, up: -3, lo: 16, round: 0.95, smile: 0,  teeth: 0,    tongue: 0.15, aprieta: 0, fuera: 0, skew: 0 },
  G:       { w: 24, h: 10, up: -1.5, lo: 10, round: 0.04, smile: 2, teeth: 1,   tongue: 0.1,  aprieta: 0, fuera: 0, skew: 0 },
  H:       { w: 25, h: 20, up: -4, lo: 20, round: 0.15, smile: 2.5, teeth: 0.45, tongue: 0.9, aprieta: 0, fuera: 0, skew: 0 },
  O:       { w: 21, h: 36, up: -8, lo: 36, round: 0.92, smile: -1, teeth: 0.05, tongue: 0.6,  aprieta: 0, fuera: 0, skew: 0 },
  sonrisa: { w: 33, h: 20, up: 4,  lo: 24, round: 0,    smile: 11, teeth: 0.8,  tongue: 0.6,  aprieta: 0, fuera: 0, skew: 0 },
  risa:    { w: 36, h: 36, up: -4, lo: 38, round: 0.08, smile: 11, teeth: 0.95, tongue: 0.95, aprieta: 0, fuera: 0, skew: 0 },
  grito:   { w: 34, h: 40, up: -8, lo: 42, round: 0.25, smile: -3, teeth: 0.85, tongue: 0.95, aprieta: 0, fuera: 0, skew: 0 },
  mueca:   { w: 26, h: 0,  up: 4,  lo: 4,  round: 0,    smile: 4,  teeth: 0,    tongue: 0,    aprieta: 0, fuera: 0, skew: 10 },
  triste:  { w: 22, h: 0,  up: -6, lo: -6, round: 0,    smile: -7, teeth: 0,    tongue: 0,    aprieta: 0, fuera: 0, skew: 0 },
  aprieta: { w: 30, h: 14, up: -2, lo: 14, round: 0,    smile: 0,  teeth: 1,    tongue: 0,    aprieta: 1, fuera: 0, skew: 0 },
  lengua:  { w: 25, h: 2,  up: 3,  lo: 5,  round: 0,    smile: 2,  teeth: 0,    tongue: 0,    aprieta: 0, fuera: 1, skew: 2 },
};
const PP_BOCA_K = ['w', 'h', 'up', 'lo', 'round', 'smile', 'teeth', 'tongue', 'aprieta', 'fuera', 'skew'];

const MASCOTA_BASE = {
  x: 540, y: 1430, escala: 1, centroX: 540, inclina: 0, bob: 0, estira: 0, sacude: 0, navidad: 0,
  ojos: 1, tam: 1, miraX: 0, miraY: 0, parpado: 0, feliz: 0, guino: '', ojosTipo: 'normal',
  cejaY: 0, cejaAng: 0, cejaAsim: 0, boca: 'X',
  mL: [-166, -112], mR: [166, -112], curvaL: 0, curvaR: 0, gestoL: 'abierta', gestoR: 'abierta',
  pieL: [-62, 0], pieR: [62, 0], pies: [-62, 62],
  ladeo: 0, cabezaN: 0, cabezaV: 0, cabezaF: 2.4, antena: 0, senal: 0,
  sudor: 0, vapor: 0, rojo: 0, signos: 0, quieto: 0, duda: 0, idea: 0, lagrimas: 0, estrellas: 0, brillo: 0,
  vaiven: 0, vaivenF: 1.5, botes: 0, botesF: 3, agitaL: [0, 0], agitaR: [0, 0], agitaF: 4, gesticula: 0,
  anda: -1, andaDe: 0, andaA: 0, andaDur: 0,
};

// los nombres que usan el presentador y los sonidos automáticos (mascotas/comun.py + SONIDOS de ejemplo.py).
// Manos (mL, mR) en coordenadas locales: a unos 230 px de su hombro como mucho (más lejos, el brazo se estira y adelgaza).
const EXPR = {
  neutro: {},
  // --- reacciones básicas
  contento: { feliz: 1, boca: 'sonrisa', cejaY: -8, antena: 8, mL: [-186, -252], mR: [186, -252], gestoL: 'palma', gestoR: 'palma' },
  risa: { feliz: 1, boca: 'risa', cejaY: -10, botes: 9, botesF: 6, vaiven: 2, vaivenF: 3, antena: 10,
          mL: [-80, -132], mR: [80, -132], gestoL: 'puno', gestoR: 'puno' },
  asombro: { tam: 1.2, cejaY: -22, boca: 'O', signos: 1, sudor: 1, estira: 0.06, antena: -12,
             mL: [-192, -356], mR: [192, -356], gestoL: 'palma', gestoR: 'palma' },
  horror: { tam: 1.16, cejaY: -16, cejaAng: -14, boca: 'grito', sudor: 1, sacude: 0.35, antena: -20,
            mL: [-160, -272], mR: [160, -272], gestoL: 'palma', gestoR: 'palma' },
  miedo: { tam: 1.1, cejaAng: -20, cejaY: -10, boca: 'aprieta', sudor: 1, sacude: 0.6, miraX: -0.4, antena: -26,
           mL: [-62, -150], mR: [62, -150], gestoL: 'puno', gestoR: 'puno' },
  exaltado: { cejaAng: 22, cejaY: 4, boca: 'grito', rojo: 1, vapor: 1, sacude: 1, antena: 6,
              gestoL: 'puno', gestoR: 'puno', mL: [-200, -420], mR: [200, -420] },
  enfado: { cejaAng: 18, boca: 'triste', rojo: 0.4, parpado: 0.25, vapor: 0.5, gestoL: 'puno', gestoR: 'puno',
            mL: [58, -150], mR: [-58, -140] },
  asco: { parpado: 0.4, cejaAng: 10, cejaAsim: 0.6, boca: 'lengua', miraX: -0.6, inclina: -4,
          mL: [-205, -150], mR: [196, -310], gestoR: 'palma' },
  triste: { cejaAng: -18, boca: 'triste', miraY: 0.5, ladeo: -4, antena: -24, mL: [-176, -104], mR: [176, -104] },
  llora: { cejaAng: -22, boca: 'grito', lagrimas: 1, ojos: 0.15, botes: 4, botesF: 5, antena: -20,
           mL: [-100, -318], mR: [100, -318], gestoL: 'puno', gestoR: 'puno' },
  // --- explicar y razonar
  pensativo: { miraX: -0.6, miraY: -0.7, cejaAsim: 1, boca: 'A', ladeo: -5, gestoR: 'puno',
               mR: [14, -182], mL: [-80, -128], gestoL: 'puno' },
  duda: { duda: 1, cejaAsim: 1, boca: 'mueca', miraY: -0.5, inclina: -5, mR: [196, -350], gestoR: 'indice' },
  idea: { idea: 1, tam: 1.08, cejaY: -18, boca: 'sonrisa', antena: 0, gestoR: 'indice', mR: [190, -440],
          estira: 0.04 },
  senala: { miraX: 0.8, gestoR: 'indice', mR: [350, -275], inclina: 3 },
  senalaArriba: { miraY: -1, miraX: 0.3, cejaY: -10, gestoR: 'indice', mR: [196, -452], boca: 'C' },
  // presentador en la esquina derecha: señala hacia la escena (a su izquierda / arriba a la izquierda)
  senalaIzq: { miraX: -0.8, gestoL: 'indice', mL: [-350, -275], inclina: -3 },
  senalaArribaIzq: { miraX: -0.5, miraY: -1, cejaY: -10, gestoL: 'indice', mL: [-232, -448], boca: 'C' },
  mira: { miraY: -1, cejaY: -12, boca: 'A' },                                               // mira el vídeo de arriba
  lupa: { gestoR: 'lupa', mR: [178, -262], miraX: 0.7, miraY: -0.3, cejaAsim: 1, parpado: 0.2, boca: 'A' },
  // --- comentar
  alto: { boca: 'D', cejaY: -14, gestoR: 'palma', mR: [212, -330], gestoL: 'palma', mL: [-212, -330],
          inclina: -3, estira: 0.03 },                                                      // «¡para, para!»
  facepalm: { boca: 'triste', ojos: 0.2, gestoR: 'palma', mR: [8, -262], vaiven: 1.5, vaivenF: 1, antena: -16 },
  encoge: { cejaY: -16, cejaAsim: 0.5, boca: 'mueca', mL: [-168, -212], mR: [168, -212], estira: -0.05, antena: 14, ladeo: 4 },
  nono: { cejaAng: 10, boca: 'mueca', gestoR: 'indice', mR: [182, -350], agitaR: [20, 4], agitaF: 4.5,
          cabezaV: 5, cabezaF: 2.2 },
  niega: { cejaAng: 8, boca: 'triste', cabezaV: 8, cabezaF: 2.4 },
  asiente: { cejaY: -6, boca: 'sonrisa', cabezaN: 10, cabezaF: 2.4 },
  picaro: { guino: 'R', cejaAsim: 1, boca: 'mueca', brillo: 1, miraX: 0.5, inclina: 2, ladeo: 6,
            gestoR: 'pulgar', mR: [168, -262] },
  susurra: { boca: 'B', parpado: 0.3, miraX: -0.8, inclina: -7, gestoL: 'palma', mL: [-112, -150] },
  aplaude: { feliz: 1, boca: 'sonrisa', mL: [-30, -170], mR: [30, -170],
             agitaL: [-22, 0], agitaR: [22, 0], agitaF: 5, botes: 3, botesF: 5 },
  euros: { ojosTipo: 'euro', tam: 1.12, boca: 'O', cejaY: -20, signos: 1, antena: -10, mL: [-186, -296], mR: [186, -296],
           gestoL: 'palma', gestoR: 'palma' },
  dolares: { ojosTipo: 'dolar', tam: 1.12, boca: 'O', cejaY: -20, signos: 1, antena: -10, mL: [-186, -296], mR: [186, -296],
             gestoL: 'palma', gestoR: 'palma' },
  desmayo: { ojosTipo: 'x', boca: 'O', estrellas: 1, inclina: -22, ladeo: 8, antena: -40,
             mL: [-225, -112], mR: [235, -300] },
  movil: { gestoR: 'movil', mR: [180, -252], miraX: 0.6, boca: 'A' },                       // «mira esto»
  // --- veredicto
  veredicto: { parpado: 0.45, cejaAsim: 1, boca: 'mueca', gestoL: 'puno', gestoR: 'puno',
               mL: [58, -150], mR: [-58, -140] },
  pulgar: { feliz: 1, boca: 'sonrisa', gestoR: 'pulgar', mR: [196, -262] },
  saluda: { feliz: 1, boca: 'sonrisa', gestoR: 'palma', mR: [186, -392], agitaR: [16, 0], agitaF: 3, antena: 10 },
  // --- gesto propio de Pip: la antena capta señal (bombilla encendida y ondas)
  senal: { senal: 1, miraY: -1, cejaY: -14, boca: 'C', estira: 0.04, mL: [-186, -332], mR: [186, -332],
           gestoL: 'palma', gestoR: 'palma' },
};

// reposo de todo lo que tocan las expresiones: para pasar de una a otra sin arrastrar restos de la anterior
const NEUTRO = { feliz: 0, tam: 1, cejaY: 0, cejaAng: 0, cejaAsim: 0, boca: 'X', parpado: 0, miraX: 0, miraY: 0,
  guino: '', ojosTipo: 'normal', ojos: 1, signos: 0, sudor: 0, rojo: 0, vapor: 0, sacude: 0, estira: 0, inclina: 0,
  gestoL: 'abierta', gestoR: 'abierta', mL: [-166, -112], mR: [166, -112], curvaL: 0, curvaR: 0,
  duda: 0, idea: 0, lagrimas: 0, estrellas: 0, brillo: 0, vaiven: 0, botes: 0, agitaL: [0, 0], agitaR: [0, 0],
  ladeo: 0, cabezaN: 0, cabezaV: 0, antena: 0, senal: 0, navidad: 0 };

// --- giro (yaw, en radianes): hacia donde mira, señala o anda. La cara se desliza sobre la esfera.
function _ppGiro(p) {
  if (p.anda >= 0) {
    const dir = Math.sign(p.andaA - p.andaDe) || 1;
    return dir * 0.42 * _clamp(p.anda / 0.12) * _clamp((1 - p.anda) / 0.16);
  }
  let g = p.miraX * 0.26 + p.inclina * 0.015;
  if (p.gestoR === 'indice' && p.mR[0] > 300) g += 0.12;
  if (p.gestoL === 'indice' && p.mL[0] < -300) g -= 0.12;
  return _clamp(g, -0.42, 0.42);
}

// --- horneado: muelles deterministas sobre toda la línea de tiempo (capa.py lo detecta y lo llama una vez).
// rawPoseFn(t) da la pose sin físicas; audioTrack, la energía de la voz (energia_voz en mascotas/__init__.py).
function bakeMascota(rawPoseFn, audioTrack, dur, fps = 30) {
  const sub = 2, dt = 1 / (fps * sub), n = Math.ceil(Math.max(0.5, dur) * fps) + 2;
  const p0 = rawPoseFn(0);
  const mk = x => ({ x, v: 0 });
  const sp = {
    giro: mk(_ppGiro(p0)), aplasta: mk(p0.estira || 0), antena: mk(p0.antena || 0), cabX: mk(0), cabY: mk(0),
    lx: mk(p0.mL[0]), ly: mk(p0.mL[1]), rx: mk(p0.mR[0]), ry: mk(p0.mR[1]),
  };
  const b0 = PP_BOCA[p0.boca] || PP_BOCA.X, spB = {};
  for (const k of PP_BOCA_K) spB[k] = mk(b0[k]);
  let prevX = p0.x, prevBob = p0.bob, prevVx = 0, prevVbob = 0, firma = '', pop = 0;
  const frames = new Array(n);
  const tieneRms = !!(audioTrack && (Array.isArray(audioTrack.rms) || (audioTrack.rms && Array.isArray(audioTrack.rms.rms))));

  for (let f = 0; f < n; f++) {
    let vis = 'X';
    for (let s = 0; s < sub; s++) {
      const t = (f + s / sub) / fps, p = rawPoseFn(t), au = rigEvalAudio(audioTrack, t);
      const vx = (p.x - prevX) / dt, vbob = (p.bob - prevBob) / dt;
      const ax = _clamp((vx - prevVx) / dt, -4000, 4000), abob = _clamp((vbob - prevVbob) / dt, -5000, 5000);
      prevX = p.x; prevBob = p.bob; prevVx = vx; prevVbob = vbob;

      // al cambiar de expresión, un «pop»: se encoge un instante y se estira (anticipación + rebote)
      const sig = `${p.boca}|${p.tam > 1.06 ? 1 : 0}|${p.feliz > 0.5 ? 1 : 0}|${p.gestoL}|${p.gestoR}|${p.ojosTipo}`;
      if (firma && sig !== firma) pop = 0.16;
      firma = sig;
      let popSq = 0;
      if (pop > 0) {
        pop = Math.max(0, pop - dt);
        const u = 1 - pop / 0.16;
        popSq = u < 0.3 ? -0.06 * Math.sin(u / 0.3 * Math.PI) : 0.08 * Math.sin((u - 0.3) / 0.7 * Math.PI);
      }
      const objSq = _clamp(p.estira + _clamp(-vbob / 1500, -0.14, 0.16) - _clamp(abob / 32000, -0.14, 0.14) * 0.6 + popSq, -0.22, 0.22);
      rigSpringStep(sp.aplasta, objSq, 260, 15, dt);
      rigSpringStep(sp.giro, _ppGiro(p), 120, 14, dt);

      const habla = p.habla && p.habla.length && t >= p.habla[0][0] && t <= p.habla[p.habla.length - 1][0];
      // antena: muelle flojo (rebota) empujado por el movimiento, los botes y los acentos de la voz
      const empuje = _clamp(-vx * 0.022, -24, 24) + _clamp(vbob * 0.03, -18, 18) + _clamp(-ax * 0.002, -10, 10)
        + (habla ? au.acento * 9 * Math.sin(t * 11) : 0);
      rigSpringStep(sp.antena, p.antena + empuje, 95, 5.5, dt);
      // la cara va un pelín por detrás del cuerpo (gelatina) y asiente con los acentos
      rigSpringStep(sp.cabX, _clamp(-vx * 0.012, -10, 10), 160, 12, dt);
      rigSpringStep(sp.cabY, _clamp(-vbob * 0.016, -12, 12) + (habla ? au.acento * 6 * Math.sin(t * 9.2) : 0), 180, 13, dt);
      // manos con inercia
      rigSpringStep(sp.lx, p.mL[0], 520, 26, dt); rigSpringStep(sp.ly, p.mL[1], 520, 26, dt);
      rigSpringStep(sp.rx, p.mR[0], 520, 26, dt); rigSpringStep(sp.ry, p.mR[1], 520, 26, dt);

      // boca: visema de la voz; en silencio real, cerrada; más abierta cuanto más fuerte suena
      let forma = p.boca || 'X', fuerza = 1;
      if (habla) {
        const v = vis_en(p.habla, t, p.boca);
        forma = (tieneRms && au.rms < 0.07 && !au.activa) ? 'X' : v;
        fuerza = tieneRms ? 0.7 + 0.6 * au.rms : 1;
      }
      vis = forma;
      const obj = PP_BOCA[forma] || PP_BOCA.X;
      for (const k of PP_BOCA_K) {
        let v = obj[k];
        if (habla && (k === 'h' || k === 'lo')) v *= fuerza;
        rigSpringStep(spB[k], v, 600, 32, dt);
      }
    }
    const boca = {};
    for (const k of PP_BOCA_K) boca[k] = spB[k].x;
    frames[f] = { giro: sp.giro.x, aplasta: sp.aplasta.x, antena: sp.antena.x, cabX: sp.cabX.x, cabY: sp.cabY.x,
      mL: [sp.lx.x, sp.ly.x], mR: [sp.rx.x, sp.ry.x], boca, vis };
  }
  return { frames, fps, dur };
}

function _ppMuestra(h, t) {
  const idx = _clamp(t * h.fps, 0, h.frames.length - 1), i0 = Math.floor(idx), i1 = Math.min(h.frames.length - 1, i0 + 1);
  const u = idx - i0, A = h.frames[i0], B = h.frames[i1];
  if (u < 1e-4 || i0 === i1) return A;
  const boca = {};
  for (const k of PP_BOCA_K) boca[k] = _lerp(A.boca[k], B.boca[k], u);
  return { giro: _lerp(A.giro, B.giro, u), aplasta: _lerp(A.aplasta, B.aplasta, u), antena: _lerp(A.antena, B.antena, u),
    cabX: _lerp(A.cabX, B.cabX, u), cabY: _lerp(A.cabY, B.cabY, u), mL: _mix(A.mL, B.mL, u), mR: _mix(A.mR, B.mR, u),
    boca, vis: u < 0.5 ? A.vis : B.vis };
}

// punto de la superficie de la esfera (ángulos u horizontal, v vertical) visto de frente tras girar (yaw) y cabecear
// (pitch): posición y cuánto se estrecha (sx, sy). Es lo que da el 2.5D: la cara «rueda» sobre la bola.
function _ppSobre(u, v, yaw, pitch, r = PP_RF) {
  const a = u + yaw, b = v + pitch;
  return { x: r * Math.sin(a) * Math.cos(b), y: PP_CY + r * Math.sin(b), sx: Math.max(0.5, Math.cos(a)), sy: Math.max(0.5, Math.cos(b)) };
}

const _F = v => v.toFixed(1);
const _vis = (e, on) => { const d = on ? '' : 'none'; if (e.style.display !== d) e.style.display = d; };

function _ppOjo(o, c, p, parpadeo, izq) {
  const cx = c.x, cy = c.y, sx = c.sx;
  const rx = PP_OJO.rx * p.tam * sx, ryMax = PP_OJO.ry * p.tam * c.sy;
  const abierto = _clamp(p.ojos * (1 - parpadeo));
  const guina = (p.guino === 'L' && izq) || (p.guino === 'R' && !izq);
  if (p.feliz > 0.5 || guina) {                         // ojos felices o guiño: arco ^
    const a = rx * 0.78, alto = guina ? 14 : 22;
    _vis(o.abierto, false); _vis(o.x, false); _vis(o.arco, true);
    o.arco.setAttribute('d', `M${_F(cx - a)},${_F(cy + 8)} Q${_F(cx)},${_F(cy - alto)} ${_F(cx + a)},${_F(cy + 8)}`);
    return;
  }
  if (p.ojosTipo === 'x') {
    const a = rx * 0.6;
    _vis(o.abierto, false); _vis(o.arco, false); _vis(o.x, true);
    o.x.setAttribute('d', `M${_F(cx - a)},${_F(cy - a)} L${_F(cx + a)},${_F(cy + a)} M${_F(cx + a)},${_F(cy - a)} L${_F(cx - a)},${_F(cy + a)}`);
    return;
  }
  if (abierto < 0.22) {                                 // cerrado (parpadeo, llorar): arco ‿
    const a = rx * 0.92, caida = 6 + (1 - abierto / 0.22) * 4;
    _vis(o.abierto, false); _vis(o.x, false); _vis(o.arco, true);
    o.arco.setAttribute('d', `M${_F(cx - a)},${_F(cy)} Q${_F(cx)},${_F(cy + caida)} ${_F(cx + a)},${_F(cy)}`);
    return;
  }
  _vis(o.arco, false); _vis(o.x, false); _vis(o.abierto, true);
  const ry = ryMax;
  for (const e of [o.clip, o.esclera, o.contorno]) {
    e.setAttribute('cx', _F(cx)); e.setAttribute('cy', _F(cy)); e.setAttribute('rx', _F(rx)); e.setAttribute('ry', _F(ry));
  }
  o.sombra.setAttribute('cx', _F(cx)); o.sombra.setAttribute('cy', _F(cy - ry * 0.85));
  o.sombra.setAttribute('rx', _F(rx * 1.2)); o.sombra.setAttribute('ry', _F(ry * 0.5));
  const px = cx + p.miraX * rx * 0.4, py = cy + p.miraY * ry * 0.36 + 2;
  if (p.ojosTipo === 'euro' || p.ojosTipo === 'dolar') {
    _vis(o.pupilaG, false); _vis(o.moneda, true);
    o.moneda.setAttribute('x', _F(px)); o.moneda.setAttribute('y', _F(py + ry * 0.42));
    o.moneda.setAttribute('font-size', _F(ry * 1.25));
    const s = p.ojosTipo === 'dolar' ? '$' : '€';
    if (o.moneda.textContent !== s) o.moneda.textContent = s;
  } else {
    _vis(o.moneda, false); _vis(o.pupilaG, true);
    const grande = p.tam > 1.1, ir = (grande ? 17 : 21) * Math.min(1.05, p.tam), pr = (grande ? 8 : 11.5) * Math.min(1.05, p.tam);
    o.iris.setAttribute('cx', _F(px)); o.iris.setAttribute('cy', _F(py)); o.iris.setAttribute('rx', _F(ir * sx)); o.iris.setAttribute('ry', _F(ir));
    o.pupila.setAttribute('cx', _F(px)); o.pupila.setAttribute('cy', _F(py)); o.pupila.setAttribute('rx', _F(pr * sx)); o.pupila.setAttribute('ry', _F(pr));
    const bx = px - ir * 0.38 * sx, by = py - ir * 0.4;
    o.brillo1.setAttribute('cx', _F(bx)); o.brillo1.setAttribute('cy', _F(by));
    o.brillo1.setAttribute('rx', _F(ir * 0.32 * sx)); o.brillo1.setAttribute('ry', _F(ir * 0.26));
    o.brillo2.setAttribute('cx', _F(px + ir * 0.36 * sx)); o.brillo2.setAttribute('cy', _F(py + ir * 0.34));
    o.brillo2.setAttribute('r', _F(Math.max(2.5, ir * 0.13)));
  }
  // párpado de arriba: un poco caído en reposo (mirada tranquila), nada si se asombra, todo al parpadear
  const sorpresa = _clamp((p.tam - 1.04) / 0.1);
  const parp = _clamp(Math.max(0.06 * (1 - sorpresa), p.parpado, parpadeo * 0.9));
  if (parp > 0.03) {
    const ly = cy - ry + 2 * ry * parp, inc = (izq ? 3 : -3) * (1 - sorpresa), arco = 5 * (1 - parp);
    _vis(o.parpSup, true); _vis(o.lineaSup, true);
    o.parpSup.setAttribute('d', `M${_F(cx - rx - 6)},${_F(cy - ry - 6)} L${_F(cx + rx + 6)},${_F(cy - ry - 6)} L${_F(cx + rx + 6)},${_F(ly - inc)} Q${_F(cx)},${_F(ly - arco)} ${_F(cx - rx - 6)},${_F(ly + inc)} Z`);
    const w = rx * Math.sqrt(Math.max(0, 1 - Math.pow((ly - cy) / ry, 2))) + 1;
    o.lineaSup.setAttribute('d', `M${_F(cx - w)},${_F(ly + inc * w / (rx + 6))} Q${_F(cx)},${_F(ly - arco)} ${_F(cx + w)},${_F(ly - inc * w / (rx + 6))}`);
  } else { _vis(o.parpSup, false); _vis(o.lineaSup, false); }
  // párpado de abajo: sube al sonreír (ojos que sonríen)
  const sube = _clamp(p._ojoSonrie || 0, 0, 0.6);
  if (sube > 0.04 && abierto > 0.35) {
    const by = cy + ry - ry * 0.5 * sube;
    _vis(o.parpInf, true);
    o.parpInf.setAttribute('d', `M${_F(cx - rx - 6)},${_F(cy + ry + 6)} L${_F(cx + rx + 6)},${_F(cy + ry + 6)} L${_F(cx + rx + 6)},${_F(by)} Q${_F(cx)},${_F(by - 7)} ${_F(cx - rx - 6)},${_F(by)} Z`);
  } else _vis(o.parpInf, false);
}

function _ppCeja(el, c, lado, p) {
  // lado -1 izquierda, 1 derecha. cejaY sube, cejaAng + enfado / - pena, cejaAsim una arriba y otra abajo
  const y0 = c.y - 58 * p.tam * c.sy + p.cejaY + (p.cejaAsim ? (lado < 0 ? -12 : 12) * p.cejaAsim : 0);
  const ang = lado * -p.cejaAng + (p.cejaAsim && lado > 0 ? -8 * p.cejaAsim : 0);
  const w = 30 * c.sx;
  el.setAttribute('transform', `rotate(${_F(ang)} ${_F(c.x)} ${_F(y0)})`);
  el.setAttribute('d', `M${_F(c.x - w)},${_F(y0 + 7)} Q${_F(c.x)},${_F(y0 - 9)} ${_F(c.x + w)},${_F(y0 + 7)}`);
}

function _ppBoca(el, b) {
  const w = Math.max(9, b.w), h = Math.max(0, b.h), sk = b.skew || 0, abre = _clamp((h - 1.2) / 5);
  const yL = -b.smile * 0.5 + sk * 0.35, yR = -b.smile * 0.5 - sk * 0.8;
  if (h < 2.2 && b.aprieta < 0.25) {                    // cerrada: una línea (sonrisa, recta, triste, torcida)
    const yc = b.up * 0.85 + b.lo * 0.35;
    el.trazo.setAttribute('d', `M${_F(-w)},${_F(yL)} Q0,${_F(yc)} ${_F(w)},${_F(yR)}`);
    el.trazo.setAttribute('stroke-width', '6');
    for (const e of [el.fondo, el.dientes, el.sep, el.lengua]) e.setAttribute('opacity', '0');
    el.menton.setAttribute('cy', _F(yc + 12)); el.menton.setAttribute('rx', _F(w * 0.55));
  } else if (b.aprieta > 0.5) {                         // dientes apretados
    const rh = 12, d = `M${_F(-w)},${-rh + 3} Q0,${-rh - 1} ${_F(w)},${-rh + 3} Q${_F(w + 5)},1 ${_F(w)},${rh} Q0,${rh + 3} ${_F(-w)},${rh} Q${_F(-w - 5)},1 ${_F(-w)},${-rh + 3} Z`;
    el.clip.setAttribute('d', d); el.fondo.setAttribute('d', d); el.trazo.setAttribute('d', d);
    el.fondo.setAttribute('opacity', '1'); el.trazo.setAttribute('stroke-width', '5');
    el.dientes.setAttribute('d', `M${_F(-w - 5)},-16 L${_F(w + 5)},-16 L${_F(w + 5)},16 L${_F(-w - 5)},16 Z`);
    el.dientes.setAttribute('opacity', '1'); el.sep.setAttribute('opacity', '0.85'); el.lengua.setAttribute('opacity', '0');
  } else {                                              // abierta: dos curvas, con dientes y lengua recortados
    const r = _clamp(b.round), cp = w * _lerp(0.64, 1.06, r);
    const top = _lerp(b.up - h * 0.16, -h * 0.36, r), bot = _lerp(b.lo + h * 0.32, h * 0.92, r);
    const cL = _lerp(yL, h * 0.18, r), cR = _lerp(yR, h * 0.18, r);
    const d = `M${_F(-w)},${_F(cL)} C${_F(-cp)},${_F(top)} ${_F(cp)},${_F(top)} ${_F(w)},${_F(cR)} C${_F(cp)},${_F(bot)} ${_F(-cp)},${_F(bot)} ${_F(-w)},${_F(cL)} Z`;
    el.clip.setAttribute('d', d); el.fondo.setAttribute('d', d); el.trazo.setAttribute('d', d);
    el.fondo.setAttribute('opacity', _F(abre)); el.trazo.setAttribute('stroke-width', '5');
    const dt = top - 4, db = top + Math.min(11, 5 + h * 0.16);
    el.dientes.setAttribute('d', `M${_F(-w * 0.9)},${_F(dt)} L${_F(w * 0.9)},${_F(dt)} L${_F(w * 0.8)},${_F(db)} Q0,${_F(db - 2.5)} ${_F(-w * 0.8)},${_F(db)} Z`);
    el.dientes.setAttribute('opacity', _F(_clamp(b.teeth) * abre)); el.sep.setAttribute('opacity', '0');
    const ly = bot - Math.max(4.5, h * 0.22);
    el.lengua.setAttribute('cx', '0'); el.lengua.setAttribute('cy', _F(ly));
    el.lengua.setAttribute('rx', _F(Math.max(8, w * 0.56))); el.lengua.setAttribute('ry', _F(Math.max(4.5, h * 0.25)));
    el.lengua.setAttribute('opacity', _F(_clamp(b.tongue) * abre));
    el.menton.setAttribute('cy', _F(bot + 6)); el.menton.setAttribute('rx', _F(w * 0.65));
  }
  el.fuera.setAttribute('opacity', _F(_clamp(b.fuera)));
}

// malla de brazo o pata (rigTaperedLimb) en sus cuatro trazos
function _ppMiembro(m, ik, r) {
  const mesh = rigTaperedLimb(ik.S, ik.E, ik.W, r.rS, r.rE, r.rW, ik.stretchRatio);
  m.relleno.setAttribute('d', mesh.fillD); m.sombra.setAttribute('d', mesh.somD);
  m.luz.setAttribute('d', mesh.rimD); m.contorno.setAttribute('d', mesh.outD);
  return mesh;
}

function crearMascota(root) {
  // ids de <defs> únicos por instancia (varias mascotas en la misma página) y su prefijo real
  const uid = rigAislarDefs(root, 'pp');
  const idG = (root.querySelector('defs [id$="g-guante"]') || {}).id;
  const pref = idG ? idG.slice(0, -'g-guante'.length) : uid;
  const guantes = ppGuantes(pref);
  const q = s => root.querySelector(s), qa = s => [...root.querySelectorAll(s)];
  const miembro = g => ({ g, relleno: g.querySelector('.pp-mb-relleno'), sombra: g.querySelector('.pp-mb-sombra'),
    luz: g.querySelector('.pp-mb-luz'), contorno: g.querySelector('.pp-mb-contorno') });
  const ojo = l => {
    const g = q(`.pp-ojo${l}`), s = c => g.querySelector(c);
    return { abierto: s('.pp-ojo-abierto'), clip: q(`.pp-ojo${l}-clip`), esclera: s('.pp-ojo-esclera'),
      sombra: s('.pp-ojo-sombra'), pupilaG: s('.pp-ojo-pupila-g'), iris: s('.pp-ojo-iris'), pupila: s('.pp-ojo-pupila'),
      brillo1: s('.pp-ojo-brillo1'), brillo2: s('.pp-ojo-brillo2'), moneda: s('.pp-ojo-moneda'),
      parpSup: s('.pp-ojo-parp-sup'), parpInf: s('.pp-ojo-parp-inf'), lineaSup: s('.pp-ojo-linea-sup'),
      contorno: s('.pp-ojo-contorno'), arco: s('.pp-ojo-arco'), x: s('.pp-ojo-x') };
  };
  const el = {
    mundo: q('.pp-mundo'), root: q('.pp-root'), cuerpo: q('.pp-cuerpo'), cabeza: q('.pp-cabeza'), cara: q('.pp-cara'),
    sombra: q('.pp-sombra'), sombraPies: [q('.pp-sombra-pieL'), q('.pp-sombra-pieR')], ao: q('.pp-ao'),
    barriga: q('.pp-barriga'), rojo: q('.pp-rojo'), rojoNivel: q('.pp-rojo-nivel'), gorro: q('.pp-gorro'),
    tallo: [q('.pp-tallo-borde'), q('.pp-tallo'), q('.pp-tallo-luz')], zocalo: q('.pp-zocalo'), bombilla: q('.pp-bombilla'),
    halo: q('.pp-halo'), rayos: q('.pp-rayos'), bombRoja: q('.pp-bombilla-roja'), ondas: qa('.pp-onda'),
    mejillas: [q('.pp-mejillaL'), q('.pp-mejillaR')], ojos: [ojo('L'), ojo('R')], cejas: [q('.pp-cejaL'), q('.pp-cejaR')],
    lagrimas: q('.pp-lagrimas'), gotas: qa('.pp-lagrima'),
    boca: { g: q('.pp-boca'), clip: q('.pp-boca-clip'), fondo: q('.pp-boca-fondo'), dientes: q('.pp-boca-dientes'),
      sep: q('.pp-boca-sep'), lengua: q('.pp-boca-lengua'), trazo: q('.pp-boca-trazo'), fuera: q('.pp-boca-fuera'),
      menton: q('.pp-boca-menton') },
    detras: q('.pp-brazos-detras'), delante: q('.pp-brazos-delante'),
    brazos: ['L', 'R'].map(l => ({ ...miembro(q(`.pp-brazo${l}`)), hombro: q(`.pp-brazo${l} .pp-mb-hombro`),
      mano: q(`.pp-brazo${l} .pp-mano`) })),
    patas: ['L', 'R'].map(l => ({ ...miembro(q(`.pp-pata${l}`)), pie: q(`.pp-pata${l} .pp-pie`) })),
    signos: q('.pp-signos'), sudor: q('.pp-sudor'), vapor: qa('.pp-vapor'), duda: q('.pp-duda'),
    estrellas: q('.pp-estrellas'), brillo: q('.pp-brillo'),
  };
  const gestos = [null, null];

  function pose(p0, horneado = null, audio = null) {
    const p = { ...MASCOTA_BASE, ...p0 }, t = p.t || 0, TAU = Math.PI * 2;
    const bk = horneado ? _ppMuestra(horneado, t) : null;
    const au = rigEvalAudio(audio, t);
    const vivo = 1 - p.quieto;

    // vida: respiración, parpadeo orgánico y micro-movimientos de la mirada
    const resp = (Math.sin(t * 2.2) * 2.8 + Math.sin(t * 3.6 + 1) * 1.0) * vivo;
    const respS = (Math.sin(t * 2.2) * 0.008 + Math.sin(t * 3.6 + 1) * 0.003) * vivo;
    const parpadeo = vivo ? rigParpadeo(t) : 0;
    p.miraX = _clamp(p.miraX + vivo * Math.sin(t * 1.7 + Math.sin(t * 0.6)) * 0.06, -1, 1);
    p.miraY = _clamp(p.miraY + vivo * Math.cos(t * 1.3) * 0.04, -1, 1);

    const shk = p.sacude ? Math.sin(t * 61) * 6 * p.sacude * vivo : 0;
    const giro = p.inclina + Math.sin(t * p.vaivenF * TAU) * p.vaiven * vivo;
    const bob = p.bob + (p.botes ? Math.sin(t * p.botesF * TAU) * p.botes * vivo : 0), hb = bob + resp;
    const osc = Math.sin(t * p.cabezaF * TAU) * vivo;
    const yaw = (bk ? bk.giro : (vivo ? _ppGiro(p) : _clamp(p.miraX * 0.22, -0.35, 0.35))) + osc * p.cabezaV * 0.035;
    const pitch = p.miraY * 0.1 + osc * p.cabezaN * 0.012;
    const sq = bk ? bk.aplasta : p.estira;
    const sqX = 1 - sq * 0.6 + respS, sqY = 1 + sq + respS * 0.6;

    // manos: muelles (si hay horneado), agitar y gesticular al hablar con la energía de la voz
    const hablando = p.habla && p.habla.length && t >= p.habla[0][0] && t <= p.habla[p.habla.length - 1][0];
    const ag = a => [Math.sin(t * p.agitaF * TAU) * a[0] * vivo, Math.cos(t * p.agitaF * TAU) * a[1] * vivo];
    const aL = ag(p.agitaL), aR = ag(p.agitaR), gA = hablando ? p.gesticula * (0.6 + 1.0 * (au.rms || 0.35)) : 0;
    const bL = bk ? bk.mL : p.mL, bR = bk ? bk.mR : p.mR;
    const mL = [bL[0] + aL[0] + Math.sin(t * 4.1 + 1) * 14 * gA + shk, bL[1] + aL[1] + Math.sin(t * 6.3) * 10 * gA + hb];
    const mR = [bR[0] + aR[0] + Math.sin(t * 5.3) * 15 * gA + shk, bR[1] + aR[1] + Math.sin(t * 7.7) * 11 * gA + hb];

    el.mundo.setAttribute('transform', `translate(${_F(p.x)},${_F(p.y)}) scale(${p.escala})`);
    el.root.setAttribute('transform', `rotate(${_F(giro)})`);
    const aire = 1 - _clamp(-bob / 240, 0, 0.6);
    el.sombra.setAttribute('transform', `scale(${_F(0.85 + 0.15 * aire * sqX)},1)`);
    el.sombra.setAttribute('opacity', _F(aire));
    // cuerpo: se aplasta y estira desde la base de la bola
    el.cuerpo.setAttribute('transform', `translate(${_F(shk)},${_F(hb)}) translate(0,-80) scale(${sqX.toFixed(3)},${sqY.toFixed(3)}) translate(0,80)`);

    // cara proyectada sobre la esfera
    const cabX = bk ? bk.cabX : 0, cabY = bk ? bk.cabY : 0;
    el.cabeza.setAttribute('transform', `rotate(${_F(p.ladeo)} 0 ${PP_CY})`);
    el.cara.setAttribute('transform', `translate(${_F(cabX)},${_F(cabY)})`);
    const bar = _ppSobre(0, 0.66, yaw * 0.8, pitch * 0.5);
    el.barriga.setAttribute('transform', `translate(${_F(bar.x)},${_F(bar.y + 143)}) translate(0,-143) scale(${_F(bar.sx)},1) translate(0,143)`);
    // rabia: el rojo sube desde abajo como un termómetro, con el borde ondulado (sin mezclar colores: no ensucia)
    const rojo = _clamp(p.rojo);
    el.rojo.setAttribute('opacity', rojo > 0.01 ? '0.95' : '0');
    if (rojo > 0.01) {
      const ny = PP_CY + PP_R - 2 * PP_R * Math.min(1.08, rojo * 1.08), ola = 7, fase = t * 9 * vivo;
      let d = `M-200,${_F(PP_CY + PP_R + 10)} L-200,${_F(ny)}`;
      for (let x = -180; x <= 200; x += 20) d += ` L${x},${_F(ny + Math.sin(x / 26 + fase) * ola)}`;
      el.rojoNivel.setAttribute('d', d + ` L200,${_F(PP_CY + PP_R + 10)} Z`);
    }
    el.barriga.setAttribute('opacity', _F(0.95 - rojo * 0.45));

    const forma = hablando ? vis_en(p.habla, t, p.boca) : (p.boca || 'X');
    const bocaE = bk ? bk.boca : (PP_BOCA[forma] || PP_BOCA.X);
    p._ojoSonrie = _clamp((bocaE.smile - 5) / 8, 0, 0.6);
    const oj = [-1, 1].map(s => _ppSobre(s * PP_OJO.u, PP_OJO.v, yaw, pitch));
    _ppOjo(el.ojos[0], oj[0], p, parpadeo, true); _ppOjo(el.ojos[1], oj[1], p, parpadeo, false);
    _ppCeja(el.cejas[0], oj[0], -1, p); _ppCeja(el.cejas[1], oj[1], 1, p);
    [-1, 1].forEach((s, i) => {
      const m = _ppSobre(s * 0.72, 0.12, yaw, pitch), mj = el.mejillas[i];
      mj.setAttribute('cx', _F(m.x)); mj.setAttribute('cy', _F(m.y - p._ojoSonrie * 8));
      mj.setAttribute('rx', _F(30 * m.sx)); mj.setAttribute('opacity', _F(_clamp(0.25 + p.feliz * 0.55 + p._ojoSonrie * 0.4 + (hablando ? au.rms * 0.15 : 0), 0, 0.9)));
    });
    el.lagrimas.setAttribute('opacity', _F(_clamp(p.lagrimas)));
    el.gotas.forEach((g, i) => {
      const o = oj[i % 2], u = p.quieto ? 0.25 + (i > 1 ? 0.5 : 0) : ((t * 1.4 + (i > 1 ? 0.5 : 0)) % 1);
      g.setAttribute('transform', `translate(${_F(o.x + (i % 2 ? 14 : -14) + (i % 2 ? 1 : -1) * u * 22)},${_F(o.y + 34 + u * 120)}) scale(${_F(1.35 - u * 0.35)})`);
      g.setAttribute('opacity', _F(1 - u * u));
    });
    const bc = _ppSobre(PP_BOCA_UV.u, PP_BOCA_UV.v, yaw, pitch);
    el.boca.g.setAttribute('transform', `translate(${_F(bc.x)},${_F(bc.y)}) scale(${_F(PP_BOCA_UV.escala * bc.sx)},${PP_BOCA_UV.escala})`);
    _ppBoca(el.boca, bocaE);

    // antena: sale de lo alto de la bola; el muelle (antena) la inclina y el tallo se curva hacia atrás
    const base = _ppSobre(0, PP_ANTENA.v, yaw, pitch, PP_R - 4);
    const angA = ((bk ? bk.antena : p.antena + Math.sin(t * 3.1) * 4 * vivo) + yaw * 20) * Math.PI / 180;
    const L = PP_ANTENA.largo, tip = [base.x + Math.sin(angA) * L, base.y - Math.cos(angA) * L];
    const ctl = [base.x + Math.sin(angA * 0.35) * L * 0.55, base.y - Math.cos(angA * 0.35) * L * 0.55];
    const dT = `M${_F(base.x)},${_F(base.y)} Q${_F(ctl[0])},${_F(ctl[1])} ${_F(tip[0])},${_F(tip[1])}`;
    el.tallo.forEach(e => e.setAttribute('d', dT));
    el.zocalo.setAttribute('transform', `translate(${_F(base.x)},${_F(base.y + 2)}) scale(${_F(base.sx)},1)`);
    el.bombilla.setAttribute('transform', `translate(${_F(tip[0])},${_F(tip[1])})`);
    const brilla = Math.max(_clamp(p.idea), _clamp(p.senal) * 0.7);
    el.halo.setAttribute('opacity', _F(brilla * (p.quieto ? 1 : 0.8 + 0.2 * Math.sin(t * 9))));
    el.rayos.setAttribute('opacity', _F(_clamp(p.idea)));
    el.rayos.setAttribute('transform', `rotate(${_F(t * 40 * vivo)}) scale(${_F(1 + 0.08 * Math.sin(t * 9) * vivo)})`);
    el.bombRoja.setAttribute('opacity', _F(_clamp(p.rojo) * (p.quieto ? 1 : 0.6 + 0.4 * Math.abs(Math.sin(t * 7)))));
    el.ondas.forEach((o, i) => {
      const u = p.quieto ? 0.2 + i * 0.3 : ((t * 1.6 + i / 3) % 1);
      o.setAttribute('opacity', _F(_clamp(p.senal) * (1 - u)));
      o.setAttribute('transform', `scale(${_F(0.9 + u * 1.6)})`);
    });
    el.gorro.setAttribute('transform', `translate(${_F(base.x)},${_F(base.y + 403)})`);

    // brazos: IK de 2 segmentos desde hombros que van sobre la esfera; el lejano pasa por detrás al girar
    const hombros = [-1, 1].map(s => {
      const h = _ppSobre(s * PP_HOMBRO.u + yaw * 0.3, PP_HOMBRO.v, yaw * 0.4, 0, PP_R - 13);
      return [h.x * sqX + shk, -80 + (h.y + 80) * sqY + hb];
    });
    const manos = [mL, mR], nombres = [p.gestoL, p.gestoR];
    for (let i = 0; i < 2; i++) {
      const lado = i ? 1 : -1, b = el.brazos[i], S = hombros[i];
      const lejos = (yaw < -0.3 && i === 0) || (yaw > 0.3 && i === 1);
      const padre = lejos && manos[i][1] > -330 ? el.detras : el.delante;
      if (b.g.parentNode !== padre) padre.appendChild(b.g);
      const dx = manos[i][0] - S[0], dy = manos[i][1] - S[1], dist = Math.hypot(dx, dy) || 1;
      const k = dist > PP_BRAZO.alcance ? PP_BRAZO.alcance / dist : 1;
      const ik = rigSolveIK2(S, [S[0] + dx * k, S[1] + dy * k], PP_BRAZO.L1, PP_BRAZO.L2, [lado * PP_BRAZO.codo[0] - yaw * 0.2, PP_BRAZO.codo[1]], PP_BRAZO.estira);
      const mesh = _ppMiembro(b, ik, PP_BRAZO);
      b.hombro.setAttribute('cx', _F(ik.S[0])); b.hombro.setAttribute('cy', _F(ik.S[1])); b.hombro.setAttribute('r', _F(mesh.rS * 0.92));
      const gesto = nombres[i] || 'abierta', recto = PP_RECTOS.has(gesto);
      const ang = recto ? (i ? 5 : -5) : Math.atan2(ik.W[1] - ik.E[1], ik.W[0] - ik.E[0]) * 180 / Math.PI;
      const fy = !recto && ik.W[0] - ik.E[0] < 0 ? -1 : 1, fx = recto && i === 0 ? -1 : 1;
      b.mano.setAttribute('transform', `translate(${_F(ik.W[0])},${_F(ik.W[1])}) rotate(${_F(ang)}) scale(${fx * PP_MANO},${fy * PP_MANO})`);
      if (gestos[i] !== gesto) { b.mano.innerHTML = guantes[gesto] || guantes.abierta; gestos[i] = gesto; }
    }

    // patas: IK cortas de la cadera al tobillo; los pies se quedan en el suelo salvo en los saltos
    const salto = Math.min(0, bob + 18), andando = p.anda >= 0, dirA = andando ? (Math.sign(p.andaA - p.andaDe) || 1) : 0;
    [p.pieL, p.pieR].forEach((pie, i) => {
      const lado = i ? 1 : -1, pt = el.patas[i];
      const cad = [lado * PP_PATA.cadera[0] * sqX + shk + yaw * 18, -80 + (PP_PATA.cadera[1] + 80) * sqY + hb * 0.6];
      const fx = pie[0] + shk + yaw * 10, fy = pie[1] + salto - 20;
      const ik = rigSolveIK2(cad, [fx - lado * 6, fy - 6], PP_PATA.L1, PP_PATA.L2, andando ? [dirA * 0.9, -0.15] : [lado * 0.5, -0.1], 1.35);
      _ppMiembro(pt, ik, PP_PATA);
      const rot = andando ? _clamp(-(pie[0] - p.pies[i]) / 24 * 10 - dirA * _clamp(-pie[1] / 34) * 10, -18, 18) : 0;
      pt.pie.setAttribute('transform', `translate(${_F(fx)},${_F(fy)}) rotate(${_F(rot)}) scale(${_F(1 - Math.abs(yaw) * 0.1)},1)`);
      const alto = _clamp(1 - (-pie[1] - salto) / 95, 0.15, 1);
      el.sombraPies[i].setAttribute('cx', _F(fx)); el.sombraPies[i].setAttribute('rx', _F(50 * (0.7 + 0.3 * alto)));
      el.sombraPies[i].setAttribute('opacity', _F(alto));
    });
    el.ao.setAttribute('transform', `translate(${_F(yaw * 20)},0)`);

    // efectos
    el.signos.setAttribute('opacity', _F(_clamp(p.signos)));
    el.signos.setAttribute('transform', `translate(-150,-470) rotate(-14) scale(${_F(0.92 + 0.08 * Math.sin(t * 18) * vivo)})`);
    el.sudor.setAttribute('opacity', _F(_clamp(p.sudor)));
    el.sudor.setAttribute('transform', `translate(150,${_F(-392 + ((t * 40) % 30) * vivo)})`);
    el.vapor.forEach((v, i) => {
      const u = p.quieto ? 0.25 + i * 0.22 : ((t * 1.3 + i / 3) % 1);
      v.setAttribute('opacity', _F(_clamp(p.vapor) * (1 - u * u * 0.9)));
      v.setAttribute('transform', `translate(${_F([-125, 125, -40][i] + Math.sin(u * 6 + i) * 10)},${_F([-430, -430, -560][i] - u * 110)}) scale(${_F(0.6 + u * 0.7)})`);
    });
    el.duda.setAttribute('opacity', _F(_clamp(p.duda)));
    el.duda.setAttribute('transform', `translate(118,${_F(-500 + Math.sin(t * 4) * 8 * vivo)}) rotate(${_F(12 + Math.sin(t * 3) * 8 * vivo)})`);
    el.brillo.setAttribute('opacity', _F(_clamp(p.brillo) * (p.quieto ? 1 : 0.55 + 0.45 * Math.abs(Math.sin(t * 5)))));
    el.brillo.setAttribute('transform', `translate(140,-395) rotate(${_F(t * 90 * vivo)}) scale(${_F(0.85 + 0.25 * Math.abs(Math.sin(t * 5)))})`);
    el.estrellas.setAttribute('opacity', _F(_clamp(p.estrellas)));
    [...el.estrellas.children].forEach((s, i) => {
      const a = t * 4 * vivo + i * TAU / 3;
      s.setAttribute('transform', `translate(${_F(Math.cos(a) * 135)},${_F(-470 + Math.sin(a) * 26)})`);
    });
    rigNavidad(root, p);
  }
  return { pose, el };
}
