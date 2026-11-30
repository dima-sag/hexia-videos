// Rig común de las mascotas animadas (fotograma a fotograma: nada de relojes ni CSS animado).
// Keyframes (`linea`), andar, visemas (boca con la voz), bocas, ojos, cejas, brazos de goma con guantes, efectos
// (sudor, signos, vapor, duda, idea, estrellas, brillo, lágrimas) y sellos de veredicto (`estampar`).
//
// Cada muñeco aporta su dibujo (svg en Python) y un JS que va DESPUÉS de este y define:
//   MASCOTA_BASE  pose por defecto (x, y, escala, mL, mR, pies…)
//   EXPR, NEUTRO  expresiones y el reposo de todo lo que tocan (para `ex`)
//   crearMascota(root) -> {pose(p), el}
// Con eso cumple lo que espera capa.py: crearMascota, ex, linea, andar y estampar.
// Lo usan todas las mascotas del motor; la de ejemplo es Pip (ejemplo.js).

const _clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const _ease = x => 1 - Math.pow(1 - _clamp(x), 3);
const _rebote = x => { x = _clamp(x); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const _lerp = (a, b, u) => a + (b - a) * u;
const _mix = (a, b, u) => Array.isArray(a) ? a.map((v, i) => _lerp(v, b[i], u)) : _lerp(a, b, u);
function _hex(c) { c = c.replace('#', ''); return [0, 2, 4].map(i => parseInt(c.slice(i, i + 2), 16)); }
function _color(a, b, u) { const A = _hex(a), B = _hex(b); return `rgb(${A.map((v, i) => Math.round(_lerp(v, B[i], u))).join(',')})`; }

// expresión lista: ex('asombro', {extra}) sin arrastrar restos de la anterior (EXPR y NEUTRO los pone el muñeco)
const ex = (nombre, extra = {}) => ({ ...NEUTRO, ...(EXPR[nombre] || {}), ...extra });

// keyframes: [{t, d (s de transición, 0.25 por defecto), e: 'rebote'|'ease', ...propiedades}], ordenados por t.
// Los números y pares [x,y] se interpolan hacia el valor de la clave en `d` segundos; los textos cambian de golpe.
// `_t[prop]` dice cuándo empezó la última clave de cada propiedad (para efectos de una vez: escupir, flash…).
function linea(keys, t, base = MASCOTA_BASE) {
  const out = { ...base }, desde = {};
  const props = new Set(); keys.forEach(k => Object.keys(k).forEach(p => { if (!['t', 'd', 'e'].includes(p)) props.add(p); }));
  for (const p of props) {
    const ks = keys.filter(k => p in k);
    let s = base[p];
    for (let i = 0; i < ks.length && ks[i].t <= t; i++) {
      const k = ks[i], d = k.d ?? 0.25, f = k.e === 'rebote' ? _rebote : _ease;
      if (s !== k[p]) desde[p] = k.t;
      if (typeof k[p] !== 'number' && !Array.isArray(k[p]) || typeof s === 'string') { s = k[p]; continue; }
      const fin = (i + 1 < ks.length && ks[i + 1].t <= t) ? ks[i + 1].t : t;
      const u = d <= 0 ? 1 : f((fin - k.t) / d);
      s = _mix(s, k[p], u);
    }
    out[p] = s;
  }
  out._t = desde;
  return out;
}

// caminar (o correr con periodo ~0.25) de x0 a x1 entre t0 y t1; fuera de ese tramo devuelve {} (no toca nada).
// Los pies salen de base.pies ([xL, xR] en reposo). También dice por dónde va: anda (0..1), andaDe, andaA y andaDur
// (el muñeco que lleva algo, como el árbol que lleva un muñeco, lo coge al empezar y lo suelta al llegar; los demás lo ignoran).
function andar(t, t0, t1, x0, x1, base = MASCOTA_BASE, periodo = 0.42) {
  if (t < t0 || t > t1) return {};
  const u = (t - t0) / (t1 - t0), dir = Math.sign(x1 - x0) || 1;
  const fase = (t - t0) / periodo * Math.PI, s = Math.sin(fase), c = Math.cos(fase);
  const frena = _clamp((t1 - t) / 0.25);              // los últimos 0.25 s se va parando
  const k = 0.42 / periodo > 1.4 ? 1.35 : 1;          // corriendo: zancada y braceo más largos
  const [pl, pr] = base.pies || [-58, 58];
  return {
    x: _lerp(x0, x1, u), bob: -Math.abs(s) * 16 * k * frena, inclina: dir * 4 * k * frena,
    pieL: [pl + dir * 22 * k * c * frena, -Math.max(0, s) * 34 * k * frena],
    pieR: [pr - dir * 22 * k * c * frena, -Math.max(0, -s) * 34 * k * frena],
    mL: [base.mL[0] - dir * 30 * k * c * frena, base.mL[1] + 10 * s * frena],
    mR: [base.mR[0] + dir * 30 * k * c * frena, base.mR[1] - 10 * s * frena],
    anda: u, andaDe: x0, andaA: x1, andaDur: t1 - t0,
  };
}

// texto -> visemas (castellano: se escribe como suena). ini/fin en s; devuelve [[t, forma], ...]
function visemas(texto, ini, fin) {
  const letras = texto.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-zñ ]/g, '');
  const forma = ch => 'a'.includes(ch) ? 'D' : 'eh'.includes(ch) ? 'C' : 'iy'.includes(ch) ? 'B' : 'o'.includes(ch) ? 'E'
    : 'u'.includes(ch) ? 'F' : 'mbpv'.includes(ch) ? 'A' : 'f'.includes(ch) ? 'G' : 'l'.includes(ch) ? 'H' : ch === ' ' ? 'X' : 'B';
  const n = Math.max(1, letras.length), paso = (fin - ini) / n, out = [];
  [...letras].forEach((ch, i) => { const f = forma(ch); if (!out.length || out[out.length - 1][1] !== f) out.push([ini + i * paso, f]); });
  out.push([fin, 'X']);
  return out;
}
const vis_en = (cues, t, def) => { let f = def; for (const [ti, fi] of cues) { if (ti <= t) f = fi; else break; } return f; };

// sello de veredicto (sello_svg en Python): cae desde grande y girado, golpea y se queda. Devuelve el temblor (px).
function estampar(el, t, t0, dur = 0.16) {
  if (!el) return 0;
  if (t < t0) { el.setAttribute('opacity', 0); return 0; }
  const u = _clamp((t - t0) / dur), s = _lerp(2.4, 1, _ease(u));
  el.setAttribute('opacity', _clamp(u * 2.5));
  el.setAttribute('transform', `translate(${el.dataset.x},${el.dataset.y}) rotate(${el.dataset.r || -12}) scale(${s})`);
  const tras = t - t0 - dur;
  return tras > 0 && tras < 0.25 ? Math.sin(tras * 90) * 14 * (1 - tras / 0.25) : 0;
}

// bocas (visemas A–H y X + expresivas), centradas en la boca. `arriba: false` = sin dientes de arriba (alpacas).
function rigBocas({ boca = '#5a1622', lengua = '#e0707a', arriba = true } = {}) {
  const B = boca, L = lengua, dA = s => arriba ? s : '';
  return {
    X: '<path d="M-22,0 Q0,11 22,0" fill="none" stroke-width="6"/>',
    A: '<path d="M-20,2 Q0,5 20,2" fill="none" stroke-width="7"/>',
    B: `<path d="M-22,-3 Q0,-7 22,-3 Q0,15 -22,-3 Z" fill="${B}"/>` + dA('<path d="M-16,-3 Q0,-6 16,-3 L14,2 Q0,0 -14,2 Z" fill="#fff" stroke="none"/>'),
    C: `<path d="M-24,-5 Q0,-9 24,-5 Q0,26 -24,-5 Z" fill="${B}"/><ellipse cx="0" cy="9" rx="10" ry="4" fill="${L}" stroke="none"/>`,
    D: `<path d="M-28,-7 Q0,-12 28,-7 Q0,42 -28,-7 Z" fill="${B}"/><ellipse cx="0" cy="17" rx="13" ry="6" fill="${L}" stroke="none"/>`,
    E: `<ellipse cx="0" cy="4" rx="15" ry="19" fill="${B}"/><ellipse cx="0" cy="14" rx="8" ry="4" fill="${L}" stroke="none"/>`,
    F: `<ellipse cx="0" cy="3" rx="9" ry="11" fill="${B}" stroke-width="7"/>`,
    G: `<path d="M-22,-1 Q0,-4 22,-1 Q0,13 -22,-1 Z" fill="${B}"/>` + dA('<rect x="-13" y="-3" width="26" height="7" rx="2" fill="#fff" stroke="none"/>'),
    H: `<path d="M-24,-5 Q0,-9 24,-5 Q0,24 -24,-5 Z" fill="${B}"/><ellipse cx="0" cy="2" rx="9" ry="5" fill="${L}" stroke="none"/>`,
    O: `<ellipse cx="0" cy="10" rx="22" ry="30" fill="${B}"/><ellipse cx="0" cy="28" rx="12" ry="6" fill="${L}" stroke="none"/>`,
    grito: `<path d="M-36,-10 Q0,-16 36,-10 Q0,58 -36,-10 Z" fill="${B}"/>` + dA('<path d="M-26,-10 Q0,-14 26,-10 L24,-2 Q0,-5 -24,-2 Z" fill="#fff" stroke="none"/>')
      + `<ellipse cx="0" cy="27" rx="16" ry="7" fill="${L}" stroke="none"/>`,
    sonrisa: `<path d="M-32,-6 Q0,36 32,-6 Q0,6 -32,-6 Z" fill="${B}"/><ellipse cx="0" cy="12" rx="12" ry="5" fill="${L}" stroke="none"/>`,
    risa: `<path d="M-38,-10 Q0,-14 38,-10 Q0,54 -38,-10 Z" fill="${B}"/>` + dA('<path d="M-30,-10 Q0,-13 30,-10 L28,-1 Q0,-4 -28,-1 Z" fill="#fff" stroke="none"/>')
      + `<ellipse cx="0" cy="24" rx="17" ry="8" fill="${L}" stroke="none"/>`,
    lengua: `<path d="M-24,0 Q0,10 24,0" fill="none" stroke-width="6"/><path d="M-4,3 Q-12,30 4,30 Q18,30 12,4 Z" fill="${L}"/><path d="M4,8 L5,22" stroke="#c45560" stroke-width="3"/>`,
    aprieta: '<rect x="-30" y="-10" width="60" height="22" rx="10" fill="#fff"/><path d="M-30,1 L30,1 M-15,-10 L-15,12 M0,-10 L0,12 M15,-10 L15,12" fill="none" stroke-width="3"/>',
    mueca: '<path d="M-24,4 Q-4,14 26,-7" fill="none" stroke-width="7"/>',
    triste: '<path d="M-20,8 Q0,-6 20,8" fill="none" stroke-width="7"/>',
  };
}

// guantes: la muñeca en el origen y la mano apuntando hacia +x. Los RECTOS no giran con el brazo (dedos arriba).
const _PUNO = '<rect x="-7" y="-13" width="14" height="26" rx="5"/><circle cx="20" cy="0" r="18"/>';
const RIG_GUANTES = {
  abierta: '<rect x="-7" y="-13" width="14" height="26" rx="5"/><ellipse cx="24" cy="0" rx="22" ry="20"/>'
    + '<ellipse cx="17" cy="-19" rx="7" ry="10" transform="rotate(-35 17 -19)"/><path d="M30,-8 L40,-8 M30,0 L42,0 M30,8 L40,8" fill="none" stroke-width="3"/>',
  indice: '<rect x="-7" y="-13" width="14" height="26" rx="5"/><circle cx="20" cy="3" r="17"/><rect x="22" y="-13" width="38" height="14" rx="7"/>',
  puno: _PUNO + '<path d="M26,-8 L34,-8 M27,0 L36,0 M26,8 L34,8" fill="none" stroke-width="3"/>',
  pulgar: '<rect x="-7" y="-13" width="14" height="26" rx="5"/><circle cx="20" cy="3" r="17"/><rect x="12" y="-42" width="14" height="32" rx="7"/>',
  palma: '<rect x="-14" y="8" width="28" height="14" rx="5"/><rect x="-23" y="-26" width="46" height="38" rx="16"/>'
    + '<rect x="-22" y="-50" width="11" height="30" rx="5.5"/><rect x="-10" y="-56" width="11" height="34" rx="5.5"/>'
    + '<rect x="2" y="-54" width="11" height="32" rx="5.5"/><rect x="13" y="-46" width="10" height="26" rx="5"/>'
    + '<ellipse cx="-27" cy="-4" rx="8" ry="14" transform="rotate(-25 -27 -4)"/>',
  movil: '<rect x="-17" y="-82" width="34" height="64" rx="7" fill="#22252e"/><rect x="-12" y="-75" width="24" height="48" rx="3" fill="#6fb7ff" stroke="none"/>'
    + '<circle cx="0" cy="-64" r="5" fill="#ff4d4d" stroke="none"/><circle cx="0" cy="-8" r="19"/><path d="M-8,-14 L8,-14" fill="none" stroke-width="3"/>',
  lupa: '<path d="M2,-12 L-14,-52" fill="none" stroke="#8a5530" stroke-width="11" stroke-linecap="round"/>'
    + '<circle cx="-24" cy="-84" r="32" fill="rgba(190,225,255,.55)" stroke-width="7"/><path d="M-38,-98 Q-30,-108 -18,-106" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round"/>'
    + '<circle cx="0" cy="0" r="19"/>',
};
const RIG_RECTOS = new Set(['palma', 'movil', 'lupa']);

// ojo: elipse blanca; iris y pupila que miran (miraX/Y); párpado (parpado) del color de la piel; feliz o guiño (arco);
// en X (desmayo) o con € / $ (ojosTipo). o: {cy, rx, ry, pupila, iris?, irisR?, out}
// El arco, la X, el brillo de la pupila y el €/$ van a escala del ojo; quien los quiera fijos los da (p. ej. un muñeco de ojos pequeños):
// arco [medio ancho, alto, alto del guiño], aspa (medio lado de la X), reflejo [dx, dy, r], moneda [dy, tamaño].
function rigOjo(g, cx, p, piel, o) {
  const cy = o.cy, rx = o.rx * p.tam, ry = o.ry * p.tam * _clamp(p.ojos, 0.06, 1), out = o.out;
  const px = cx + p.miraX * rx * 0.42, py = cy + p.miraY * ry * 0.4, grande = p.tam > 1.1;
  const guina = (p.guino === 'L' && cx < 0) || (p.guino === 'R' && cx > 0);
  if (p.feliz > 0.5 || guina) {
    const [a, alto, altoG] = o.arco || [o.rx * 0.73, o.rx * 0.68, o.rx * 0.44];
    g.innerHTML = `<path d="M${cx - a},${cy + 8} Q${cx},${cy - (guina ? altoG : alto)} ${cx + a},${cy + 8}" fill="none" stroke="${out}" stroke-width="10" stroke-linecap="round"/>`;
    return;
  }
  if (p.ojosTipo === 'x') {
    const a = o.aspa ?? o.rx * 0.58;
    g.innerHTML = `<path d="M${cx - a},${cy - a} L${cx + a},${cy + a} M${cx + a},${cy - a} L${cx - a},${cy + a}" stroke="${out}" stroke-width="11" stroke-linecap="round"/>`;
    return;
  }
  let s = `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="#fff" stroke="${out}" stroke-width="5"/>`;
  if ((p.ojosTipo === 'euro' || p.ojosTipo === 'dolar') && p.ojos > 0.25) {
    const [dy, tam] = o.moneda || [rx * 0.42, rx * 1.22];
    s += `<text x="${cx}" y="${cy + dy}" text-anchor="middle" font-family="Inter, sans-serif" font-weight="900" font-size="${tam}" fill="#1f8a55">${p.ojosTipo === 'euro' ? '€' : '$'}</text>`;
  } else if (p.ojos > 0.25) {
    const pr = o.pupila * (grande ? 0.72 : 1);
    const [bx, by, br] = o.reflejo || [pr * 0.36, pr * 0.42, Math.max(3.5, pr * 0.36)];
    if (o.iris && !grande) s += `<circle cx="${px}" cy="${py}" r="${o.irisR}" fill="${o.iris}"/>`;
    s += `<circle cx="${px}" cy="${py}" r="${pr}" fill="#14121c"/><circle cx="${px - bx}" cy="${py - by}" r="${br}" fill="#fff"/>`;
  }
  if (p.parpado > 0.02) {
    const ly = cy - ry + 2 * ry * p.parpado, w = rx * Math.sqrt(Math.max(0, 1 - Math.pow((ly - cy) / ry, 2)));
    s += `<path d="M${cx - w - 3},${ly} A${rx + 3},${ry + 3} 0 ${p.parpado > 0.5 ? 1 : 0} 1 ${cx + w + 3},${ly} Z" fill="${piel}" stroke="${out}" stroke-width="5"/>`;
  }
  g.innerHTML = s;
}

// ceja sobre el ojo: sube (cejaY), se inclina (cejaAng: + enfado, - pena) o una arriba y otra abajo (cejaAsim).
// o: {cy, sube (px sobre el centro del ojo), ancho (medio), grosor, color}
function rigCeja(g, cx, lado, p, o) {
  const y0 = o.cy - o.sube * p.tam + p.cejaY + (p.cejaAsim ? (lado < 0 ? -12 : 14) * p.cejaAsim : 0);
  const ang = lado * -p.cejaAng + (p.cejaAsim && lado > 0 ? -8 * p.cejaAsim : 0);
  g.setAttribute('transform', `rotate(${ang} ${cx} ${y0})`);
  g.innerHTML = `<path d="M${cx - o.ancho},${y0 + 6} Q${cx},${y0 - 10} ${cx + o.ancho},${y0 + 6}" fill="none" stroke="${o.color}" stroke-width="${o.grosor}" stroke-linecap="round"/>`;
}

// brazo de goma del hombro S a la mano H (curva: cuánto se arquea) y su guante. `paths`: los trazos del brazo
// (p. ej. borde + relleno); `est`: gesto actual de cada mano (para no rehacer el guante cada fotograma).
// o: {guantes, rectos, escala}
function rigGoma(paths, mano, S, H, curva, gesto, i, est, o) {
  const dx = H[0] - S[0], dy = H[1] - S[1], L = Math.hypot(dx, dy) || 1;
  const C = [(S[0] + H[0]) / 2 - dy / L * curva, (S[1] + H[1]) / 2 + dx / L * curva];
  const d = `M${S[0]},${S[1]} Q${C[0]},${C[1]} ${H[0]},${H[1]}`;
  paths.forEach(pa => pa.setAttribute('d', d));
  if (!mano) return;
  const recto = o.rectos.has(gesto), e = o.escala;
  const ang = recto ? (i ? 8 : -8) : Math.atan2(H[1] - C[1], H[0] - C[0]) * 180 / Math.PI;
  mano.setAttribute('transform', `translate(${H[0]},${H[1]}) rotate(${ang}) scale(${recto && i === 0 ? -e : e},${e})`);
  if (est[i] !== gesto) { mano.innerHTML = o.guantes[gesto] || o.guantes.abierta; est[i] = gesto; }
}

// efectos (si el muñeco los tiene): P = posiciones {signos: [x,y] (pivote), vapor: [x,y], duda, idea, brillo: [x,y],
// estrellas: [x,y,radio]}. El sudor y las lágrimas ya están dibujados en su sitio.
function rigEfectos(el, p, t, P) {
  const TAU = Math.PI * 2;
  if (el.sudor) { el.sudor.setAttribute('opacity', _clamp(p.sudor)); el.sudor.setAttribute('transform', `translate(0,${(t * 40) % 30 * p.sudor})`); }
  if (el.signos) {
    const [x, y] = P.signos;
    el.signos.setAttribute('opacity', _clamp(p.signos));
    el.signos.setAttribute('transform', `translate(${x},${y}) scale(${0.9 + 0.1 * Math.sin(t * 18)}) translate(${-x},${-y})`);
  }
  (el.vapor || []).forEach((v, i) => {
    const u = ((t * 1.3 + i / 3) % 1);
    v.setAttribute('opacity', _clamp(p.vapor) * (1 - u));
    v.setAttribute('transform', `translate(${P.vapor[0] + (i - 1) * 70 + Math.sin(u * 6 + i) * 10},${P.vapor[1] - u * 120}) scale(${0.6 + u * 0.8})`);
  });
  if (el.duda) {
    el.duda.setAttribute('opacity', _clamp(p.duda));
    el.duda.setAttribute('transform', `translate(${P.duda[0]},${P.duda[1] + Math.sin(t * 4) * 8}) rotate(${Math.sin(t * 3) * 8})`);
  }
  if (el.idea) { el.idea.setAttribute('opacity', _clamp(p.idea)); el.idea.setAttribute('transform', `translate(${P.idea[0]},${P.idea[1]}) scale(${1 + 0.06 * Math.sin(t * 9)})`); }
  if (el.brillo) {
    el.brillo.setAttribute('opacity', _clamp(p.brillo) * (0.55 + 0.45 * Math.abs(Math.sin(t * 5))));
    el.brillo.setAttribute('transform', `translate(${P.brillo[0]},${P.brillo[1]}) rotate(${t * 90}) scale(${0.8 + 0.3 * Math.abs(Math.sin(t * 5))})`);
  }
  if (el.estrellas) {
    const [x, y, r] = P.estrellas;
    el.estrellas.setAttribute('opacity', _clamp(p.estrellas));
    [...el.estrellas.children].forEach((s, i) => { const a = t * 4 + i * TAU / 3; s.setAttribute('transform', `translate(${x + Math.cos(a) * r},${y + Math.sin(a) * 26})`); });
  }
  if (el.lagrimas) {
    el.lagrimas.setAttribute('opacity', _clamp(p.lagrimas));
    [...el.lagrimas.children].forEach((d, i) => d.setAttribute('transform', `translate(0,${((t * 1.6 + i * 0.5) % 1) * 150})`));
  }
}

// ---------- Primitivas compartidas 2.5D (reutilizables por cualquier mascota nueva) ----------

// Pre-compilador rápido de keyframes `linea`: evita filtrar todas las claves en cada sub-paso del horneado.
function compileLinea(keys, base = MASCOTA_BASE) {
  const byProp = new Map();
  for (const k of keys) {
    for (const p in k) {
      if (p === 't' || p === 'd' || p === 'e') continue;
      let arr = byProp.get(p);
      if (!arr) { arr = []; byProp.set(p, arr); }
      arr.push({ t: k.t, d: k.d ?? 0.25, reb: k.e === 'rebote', v: k[p] });
    }
  }
  const tracks = [];
  for (const [prop, ks] of byProp.entries()) tracks.push({ prop, ks });
  return { base, tracks };
}

function evalLineaFast(compiled, t) {
  const out = { ...compiled.base };
  const desde = {};
  const tracks = compiled.tracks;
  for (let ti = 0; ti < tracks.length; ti++) {
    const { prop, ks } = tracks[ti];
    let s = compiled.base[prop];
    for (let i = 0; i < ks.length && ks[i].t <= t; i++) {
      const k = ks[i];
      if (s !== k.v) desde[prop] = k.t;
      if ((typeof k.v !== 'number' && !Array.isArray(k.v)) || typeof s === 'string') { s = k.v; continue; }
      const fin = (i + 1 < ks.length && ks[i + 1].t <= t) ? ks[i + 1].t : t;
      const u = k.d <= 0 ? 1 : (k.reb ? _rebote : _ease)((fin - k.t) / k.d);
      s = Array.isArray(s) ? [s[0] + (k.v[0] - s[0]) * u, s[1] + (k.v[1] - s[1]) * u] : s + (k.v - s) * u;
    }
    out[prop] = s;
  }
  out._t = desde;
  return out;
}

// Integrador de muelle amortiguado 1D para físicas secundarias deterministas.
function rigSpringStep(st, target, stiffness, damping, dt) {
  const f = (target - st.x) * stiffness - st.v * damping;
  st.v += f * dt;
  st.x += st.v * dt;
  return st.x;
}

// Cinemática inversa 2D de 2 segmentos con estiramiento elástico cartoon (la muñeca nunca se desconecta).
function rigSolveIK2(S, T, L1, L2, pref, maxStretch = 2.15) {
  let dx = T[0] - S[0], dy = T[1] - S[1];
  let d = Math.hypot(dx, dy);
  const baseSum = L1 + L2;
  const minD = Math.abs(L1 - L2) + 8;
  if (d < minD) {
    if (d < 1e-3) { dx = pref[0]; dy = pref[1]; d = Math.hypot(dx, dy) || 1; }
    const sc = minD / d;
    dx *= sc; dy *= sc; d = minD;
  }
  let l1 = L1, l2 = L2, stretchRatio = 1.0;
  if (d > baseSum - 3) {
    const targetSum = Math.min(baseSum * maxStretch, d + 4.5);
    stretchRatio = targetSum / baseSum;
    l1 = L1 * stretchRatio;
    l2 = L2 * stretchRatio;
    if (d > targetSum - 0.5) {
      const sc = (targetSum - 0.5) / d;
      dx *= sc; dy *= sc; d = targetSum - 0.5;
    }
  }
  const W = [S[0] + dx, S[1] + dy];
  const a = Math.atan2(dy, dx);
  const cosA = _clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1);
  const alpha = Math.acos(cosA);
  const E1 = [S[0] + l1 * Math.cos(a + alpha), S[1] + l1 * Math.sin(a + alpha)];
  const E2 = [S[0] + l1 * Math.cos(a - alpha), S[1] + l1 * Math.sin(a - alpha)];
  const midX = (S[0] + W[0]) * 0.5, midY = (S[1] + W[1]) * 0.5;
  const dot1 = (E1[0] - midX) * pref[0] + (E1[1] - midY) * pref[1];
  const dot2 = (E2[0] - midX) * pref[0] + (E2[1] - midY) * pref[1];
  const E = dot1 >= dot2 ? E1 : E2;
  return { S, E, W, stretchRatio };
}

// Malla vectorial orgánica ahusada para brazos y piernas (relleno, sombra, luz de borde y contorno).
function rigTaperedLimb(S, E, W, rS, rE, rW, stretchRatio = 1.0) {
  const thin = _clamp(1 / Math.sqrt(Math.max(1, stretchRatio)), 0.82, 1.0);
  rS *= thin; rE *= thin; rW *= thin;
  const nrm = (A, B) => {
    const dx = B[0] - A[0], dy = B[1] - A[1], L = Math.hypot(dx, dy) || 1;
    return [-dy / L, dx / L];
  };
  const n1 = nrm(S, E), n2 = nrm(E, W);
  let nx = n1[0] + n2[0], ny = n1[1] + n2[1];
  const nL = Math.hypot(nx, ny);
  const nM = nL > 0.15 ? [nx / nL, ny / nL] : n1;
  const dot = Math.max(0.50, n1[0] * nM[0] + n1[1] * nM[1]);
  const rEm = rE / Math.min(1.20, Math.max(0.88, dot));

  const sL = [S[0] + n1[0] * rS, S[1] + n1[1] * rS];
  const sR = [S[0] - n1[0] * rS, S[1] - n1[1] * rS];
  const eL = [E[0] + nM[0] * rEm, E[1] + nM[1] * rEm];
  const eR = [E[0] - nM[0] * rEm, E[1] - nM[1] * rEm];
  const wL = [W[0] + n2[0] * rW, W[1] + n2[1] * rW];
  const wR = [W[0] - n2[0] * rW, W[1] - n2[1] * rW];

  const m1L = [_lerp(sL[0], eL[0], 0.56), _lerp(sL[1], eL[1], 0.56)];
  const m2L = [_lerp(eL[0], wL[0], 0.44), _lerp(eL[1], wL[1], 0.44)];
  const m1R = [_lerp(sR[0], eR[0], 0.56), _lerp(sR[1], eR[1], 0.56)];
  const m2R = [_lerp(eR[0], wR[0], 0.44), _lerp(eR[1], wR[1], 0.44)];
  const F = v => v.toFixed(1);

  const fillD =
    `M${F(sL[0])},${F(sL[1])} L${F(m1L[0])},${F(m1L[1])} Q${F(eL[0])},${F(eL[1])} ${F(m2L[0])},${F(m2L[1])} L${F(wL[0])},${F(wL[1])} `
    + `A${F(rW)},${F(rW)} 0 0 0 ${F(wR[0])},${F(wR[1])} `
    + `L${F(m2R[0])},${F(m2R[1])} Q${F(eR[0])},${F(eR[1])} ${F(m1R[0])},${F(m1R[1])} L${F(sR[0])},${F(sR[1])} `
    + `A${F(rS)},${F(rS)} 0 0 0 ${F(sL[0])},${F(sL[1])} Z`;

  const lightL = nM[0] * -0.72 + nM[1] * -0.69;
  const litS = lightL >= 0 ? sL : sR, litE = lightL >= 0 ? eL : eR, litW = lightL >= 0 ? wL : wR;
  const shS = lightL >= 0 ? sR : sL, shE = lightL >= 0 ? eR : eL, shW = lightL >= 0 ? wR : wL;
  const cS = [S[0] + (shS[0] - S[0]) * 0.25, S[1] + (shS[1] - S[1]) * 0.25];
  const cE = [E[0] + (shE[0] - E[0]) * 0.25, E[1] + (shE[1] - E[1]) * 0.25];
  const cW = [W[0] + (shW[0] - W[0]) * 0.25, W[1] + (shW[1] - W[1]) * 0.25];

  const somD =
    `M${F(cS[0])},${F(cS[1])} Q${F(cE[0])},${F(cE[1])} ${F(cW[0])},${F(cW[1])} `
    + `L${F(shW[0])},${F(shW[1])} Q${F(shE[0])},${F(shE[1])} ${F(shS[0])},${F(shS[1])} Z`;

  const inset = (P, C, k = 0.26) => [P[0] + (C[0] - P[0]) * k, P[1] + (C[1] - P[1]) * k];
  const r0 = inset(litS, S, 0.26), r1 = inset(litE, E, 0.26), r2 = inset(litW, W, 0.30);
  const rimD = `M${F(r0[0])},${F(r0[1])} Q${F(r1[0])},${F(r1[1])} ${F(r2[0])},${F(r2[1])}`;

  const outD =
    `M${F(sL[0])},${F(sL[1])} L${F(m1L[0])},${F(m1L[1])} Q${F(eL[0])},${F(eL[1])} ${F(m2L[0])},${F(m2L[1])} L${F(wL[0])},${F(wL[1])} `
    + `M${F(wR[0])},${F(wR[1])} L${F(m2R[0])},${F(m2R[1])} Q${F(eR[0])},${F(eR[1])} ${F(m1R[0])},${F(m1R[1])} L${F(sR[0])},${F(sR[1])}`;

  return { fillD, somD, rimD, outD, rS };
}

// Lee energía vocal {rms, activa, acento} en el segundo `t` (acepta formato directo o {rms: {...}}).
function rigEvalAudio(audioTrack, t) {
  if (!audioTrack) return { rms: 0, activa: 0, acento: 0 };
  const r = (audioTrack.rms && !Array.isArray(audioTrack.rms)) ? audioTrack.rms : audioTrack;
  if (!r || !Array.isArray(r.rms) || !r.rms.length || !r.paso) return { rms: 0, activa: 0, acento: 0 };
  const idx = t / r.paso;
  const i0 = Math.max(0, Math.min(r.rms.length - 1, Math.floor(idx)));
  const i1 = Math.min(r.rms.length - 1, i0 + 1);
  const f = _clamp(idx - i0);
  return {
    rms: _lerp(r.rms[i0], r.rms[i1], f),
    activa: (r.activa && r.activa[i0]) ? 1 : 0,
    acento: r.acento ? _lerp(r.acento[i0], r.acento[i1], f) : 0,
  };
}

// Reasigna IDs únicos dentro de <defs> por instancia SVG (evita colisiones en hojas multi-tarjeta).
let _rigInstSeq = 0;
function rigAislarDefs(root, prefBase = 'r') {
  const uid = `${prefBase}${++_rigInstSeq}-`;
  const defs = root && root.querySelector('defs');
  if (!defs) return uid;
  const renameMap = new Map();
  defs.querySelectorAll('[id]').forEach(n => {
    const oldId = n.getAttribute('id');
    const newId = uid + oldId;
    renameMap.set(oldId, newId);
    n.setAttribute('id', newId);
  });
  if (!renameMap.size) return uid;
  const fixUrl = val => val && val.replace(/url\(#([^)]+)\)/g, (_, id) => `url(#${renameMap.get(id) || id})`);
  const attrs = ['fill', 'stroke', 'filter', 'clip-path'];
  root.querySelectorAll('*').forEach(el => {
    for (const a of attrs) {
      if (el.hasAttribute(a)) el.setAttribute(a, fixUrl(el.getAttribute(a)));
    }
    if (el.hasAttribute('href')) {
      const h = el.getAttribute('href');
      if (h && h.startsWith('#')) {
        const id = h.slice(1);
        if (renameMap.has(id)) el.setAttribute('href', '#' + renameMap.get(id));
      }
    }
  });
  return uid;
}

// Parpadeo orgánico determinista (simples y dobles) válido para cualquier duración.
function rigParpadeo(t) {
  const ciclo = 14.0;
  const tm = ((t % ciclo) + ciclo) % ciclo;
  const blinks = [
    [1.06, 0.14], [2.98, 0.13], [3.16, 0.14],
    [5.02, 0.14], [7.42, 0.14], [9.58, 0.13], [9.78, 0.14], [12.18, 0.14],
  ];
  let cierre = 0;
  for (const [tb, db] of blinks) {
    if (tm >= tb && tm <= tb + db) {
      const u = (tm - tb) / db;
      const v = u < 0.35 ? u / 0.35 : 1 - (u - 0.35) / 0.65;
      cierre = Math.max(cierre, Math.sin(_clamp(v) * Math.PI * 0.5));
    }
  }
  return cierre;
}

// Activa/oculta el pack estacional de Navidad (`navidad: 1`) sin consultas DOM por fotograma.
function rigNavidad(root, p) {
  if (!root) return;
  if (!root._ceNav) {
    root._ceNav = [...root.querySelectorAll('.ce-nav-gorro, .ce-nav-bufanda')];
    root._ceNavLast = -1;
  }
  const op = _clamp(p && p.navidad ? p.navidad : 0);
  if (op === root._ceNavLast) return;
  root._ceNavLast = op;
  for (const el of root._ceNav) el.setAttribute('opacity', op.toFixed(3));
}

const solveIK2 = rigSolveIK2;
const buildTaperedLimb = rigTaperedLimb;
const evalAudio = rigEvalAudio;
