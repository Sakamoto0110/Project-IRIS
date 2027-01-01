/* Iris • A09 • facial rig, authored in the 1024 × 1536 reference space.
 * This file is self-contained. Only the already-decoded reference is sampled.
 * Left and right refer to the displayed image. Neutral paints no pixels.
 */
(function (host) {
  'use strict';

  const controls = [
    ['gazeX', 'Olhar horizontal', 'Olhos', -1],
    ['gazeY', 'Olhar vertical', 'Olhos', -1],
    ['blinkLeft', 'Fechar à esquerda', 'Olhos'],
    ['blinkRight', 'Fechar à direita', 'Olhos'],
    ['eyeWide', 'Abertura dos olhos', 'Olhos', -1],
    ['squint', 'Elevar as pálpebras', 'Olhos'],
    ['browLeft', 'Altura à esquerda', 'Sobrancelhas', -1],
    ['browRight', 'Altura à direita', 'Sobrancelhas', -1],
    ['browTilt', 'Inclinação', 'Sobrancelhas', -1],
    ['mouthOpen', 'Abrir a boca', 'Boca'],
    ['mouthWidth', 'Largura', 'Boca', -1],
    ['smile', 'Curva dos lábios', 'Boca', -1],
    ['smirk', 'Assimetria', 'Boca', -1],
    ['round', 'Arredondar', 'Boca'],
    ['teeth', 'Mostrar os dentes', 'Boca'],
    ['tongue', 'Elevar a língua', 'Boca'],
    ['blush', 'Corar', 'Bochechas']
  ].map(([id, label, group, min = 0]) =>
    Object.freeze({id, key: id, label, group, min, max: 1, step: 0.01, default: 0}));

  const poses = {
    neutral: ['Neutra', {}],
    smile: ['Sorriso leve', {smile: .56, mouthWidth: .21, blush: .14, squint: .1}],
    happy: ['Contente', {smile: .86, mouthWidth: .38, mouthOpen: .47, teeth: .62, squint: .48, browLeft: .27, browRight: .22, blush: .43}],
    laughing: ['Rindo', {blinkLeft: 1, blinkRight: 1, squint: 1, smile: 1, mouthWidth: .84, mouthOpen: .98, teeth: .94, blush: .67, browLeft: .35, browRight: .36, browTilt: .26}],
    worried: ['Preocupada', {browTilt: .92, browLeft: .08, browRight: .12, smile: -.47, mouthWidth: -.35, mouthOpen: .14, gazeX: .26, gazeY: .15, eyeWide: .2}],
    sad: ['Triste', {browTilt: .92, browLeft: -.35, browRight: -.33, gazeY: .8, gazeX: -.28, eyeWide: -.46, smile: -.73, mouthWidth: -.14, blush: .26}],
    angry: ['Irritada', {browTilt: -1, browLeft: -.64, browRight: -.64, eyeWide: -.18, squint: .31, mouthWidth: .17, smile: -.72, mouthOpen: .24, teeth: 1, blush: .25}],
    determined: ['Determinada', {browTilt: -.75, browLeft: -.24, browRight: -.24, eyeWide: -.21, squint: .35, smile: -.18, mouthWidth: -.2, gazeY: -.1}],
    startled: ['Assustada', {browLeft: 1, browRight: 1, browTilt: .25, eyeWide: 1, mouthOpen: .8, round: .81, mouthWidth: -.4, smile: -.13}],
    sleepy: ['Sonolenta', {blinkLeft: .62, blinkRight: .67, eyeWide: -.19, gazeY: .36, browLeft: -.42, browRight: -.35, smile: -.2, mouthWidth: -.6, mouthOpen: .29, round: .59}],
    wink: ['Piscadela', {blinkRight: 1, squint: .38, smile: .8, smirk: .39, mouthWidth: .28, mouthOpen: .3, teeth: .37, blush: .47, browLeft: .28, browRight: -.35}],
    shy: ['Tímida', {gazeX: -.7, gazeY: .53, eyeWide: -.24, browTilt: .53, browLeft: -.25, browRight: -.18, smile: .36, mouthWidth: -.4, blush: .97}],
    curious: ['Curiosa', {browLeft: .95, browRight: -.31, gazeX: -.63, gazeY: -.45, eyeWide: .3, mouthOpen: .31, round: .55, mouthWidth: -.5, smirk: -.23}],
    skeptical: ['Desconfiada', {browLeft: -.66, browRight: .94, browTilt: -.31, gazeX: .76, eyeWide: -.36, blinkLeft: .31, smile: -.25, smirk: -.7, mouthWidth: -.21}],
    smug: ['Convencida', {browLeft: .54, browRight: -.4, browTilt: -.4, gazeX: -.26, gazeY: .05, eyeWide: -.48, smile: .59, smirk: 1, mouthWidth: .27}],
    blink: ['Olhos fechados', {blinkLeft: 1, blinkRight: 1}]
  };
  const phonemes = {
    rest: ['Repouso', {}],
    A: ['A', {mouthOpen: .92, mouthWidth: .02, round: .22, teeth: .45}],
    E: ['E', {mouthOpen: .45, mouthWidth: .45, round: .05, teeth: .77}],
    I: ['I', {mouthOpen: .23, mouthWidth: .64, round: 0, teeth: .94}],
    O: ['O', {mouthOpen: .77, mouthWidth: -.19, round: .83, teeth: 0}],
    U: ['U', {mouthOpen: .37, mouthWidth: -.62, round: 1, teeth: 0}],
    M: ['M · B · P', {mouthOpen: 0, mouthWidth: -.18, round: .05, teeth: 0, smile: -.09, smirk: 0}],
    F: ['F · V', {mouthOpen: .25, mouthWidth: -.05, round: .17, teeth: 1, smile: -.11}],
    L: ['L · T · D', {mouthOpen: .51, mouthWidth: .15, round: .08, teeth: .58, tongue: 1}]
  };
  const choices = data => Object.freeze(Object.entries(data).map(([id, [label]]) => Object.freeze({id, label})));
  const clamp = (n, min = 0, max = 1) => Math.max(min, Math.min(max, n));
  const mix = (a, b, t) => a + (b - a) * t;
  const ease = t => (t = clamp(t), t * t * (3 - 2 * t));
  const settings = (table, id) => Object.prototype.hasOwnProperty.call(table, id) ? table[id][1] : {};

  function resolve(cfg = {}) {
    cfg = cfg || {};
    const pose = settings(poses, cfg.preset);
    const voice = settings(phonemes, String(cfg.viseme || '').toUpperCase());
    const state = {};
    for (const {id, min, max} of controls) {
      const value = cfg[id];
      state[id] = clamp(Number.isFinite(value) ? value : (voice[id] ?? pose[id] ?? 0), min, max);
    }
    return state;
  }

  function outline(c, points) {
    c.beginPath();
    c.moveTo(...points[0]);
    for (let i = 1; i < points.length; ++i) {
      const p = points[i];
      if (p.length === 2) c.lineTo(...p);
      else if (p.length === 4) c.quadraticCurveTo(...p);
      else c.bezierCurveTo(...p);
    }
  }
  function fill(c, color, points) {
    outline(c, points);
    c.closePath();
    c.fillStyle = color;
    c.fill();
  }
  function clip(c, points) {
    outline(c, points);
    c.closePath();
    c.clip();
  }
  function line(c, color, width, points) {
    outline(c, points);
    c.lineCap = 'round';
    c.lineJoin = 'round';
    c.strokeStyle = color;
    c.lineWidth = width;
    c.stroke();
  }
  function oval(c, color, x, y, rx, ry, rotation = 0) {
    c.beginPath();
    c.ellipse(x, y, rx, ry, rotation, 0, Math.PI * 2);
    c.fillStyle = color;
    c.fill();
  }
  function fade(c, coords, stops) {
    const g = c.createLinearGradient(...coords);
    for (const [pos, color] of stops) g.addColorStop(pos, color);
    return g;
  }
  function haze(c, x, y, rx, ry, rgb, opacity, angle = 0) {
    c.save();
    c.translate(x, y);
    c.rotate(angle);
    c.scale(rx, ry);
    const g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, 'rgba(' + rgb + ',' + opacity + ')');
    g.addColorStop(.54, 'rgba(' + rgb + ',' + (opacity * .58) + ')');
    g.addColorStop(1, 'rgba(' + rgb + ',0)');
    c.fillStyle = g;
    c.fillRect(-1, -1, 2, 2);
    c.restore();
  }

  // The two brows pass over separate hair locks. Sample exposed scanlines
  // just above and below the brows, following each strand across the narrow
  // missing section. Only the first use of a given A09 needs this work.
  const plates = new WeakMap();
  function cleanBand(c, image, right) {
    const a = right ? [518,526.64,550.95,556.68,558.75,568.23,571] :
      [443,444.85,449.86,455.43,459.17,461.84,472.51,475.93,484.45,497.84,501];
    const b = right ? [518,521.68,552.75,555.67,563.23,568.34,571] :
      [443,444.47,449.18,450.74,453.23,459.43,464.47,467.61,484.82,492.06,501];
    const x0 = a[0];
    const sx = image.width / 1024, sy = image.height / 1536;
    for (let row = 1; row < 24; ++row) {
      const t = row / 24;
      const srcA = 183 * sy, srcB = 195 * sy;
      const at = i => mix(a[i],b[i],t);
      for (let i = 1; i < a.length; ++i) {
        const x = Math.round((at(i-1)-x0)*2);
        const w = Math.round((at(i)-x0)*2)-x;
        if (w <= 0) continue;
        const sample = (base,src) => {
          const left = base[i-1] + x0 + .5 * x - at(i-1);
          const end = base[i] + x0 + .5 * (x + w) - at(i);
          c.drawImage(image,left*sx,src,(end-left)*sx,.5*sy,x,row,w,1);
        };
        sample(a,srcA);
        c.globalAlpha = t;
        sample(b,srcB);
        c.globalAlpha = 1;
      }
    }
    if (!right) {
      c.save();
      c.setTransform(2,0,0,2,-886,-366);
      fill(c,'rgba(114,55,46,.26)',[[484.89,189.08],[491.96,190.57,497.56,182.39],
        [491.95,195.01],[485,195.01]]);
      line(c,'rgba(59,25,21,.82)',.65,[[484.77,189.05],[492.18,190.75,497.58,182.93]]);
      c.restore();
    }
  }

  function eraseBrow(c, image, right) {
    if (!image || !image.width) return;
    let pair = plates.get(image);
    if (!pair) {
      pair = [buffer(c,116,25),buffer(c,106,25)];
      if (!pair[0] || !pair[1]) return;
      pair.forEach((ctx,i) => cleanBand(ctx, image, i === 1));
      plates.set(image, pair);
    }
    const layer = pair[Number(right)].canvas;
    c.drawImage(layer, right ? 518 : 443,183,layer.width * .5,12.5);
  }

  function paintBrow(c, s, right, image) {
    const h = right ? s.browRight : s.browLeft;
    const tilt = s.browTilt;
    eraseBrow(c, image, right);
    c.save();
    c.translate(right ? 568.57 : 445, right ? 189.78 : 190.15);
    c.scale(right ? -.96 : 1, 1);
    // Tension pulls both inner tips towards the nose.
    const outer = -h * 4.7 + tilt * 3.18;
    const middle = -2.65 - h * 6.7 + (right ? -.3 : 0);
    const inner = 2.48 - h * 5.15 - tilt * 6.72;
    const end = 48.7 + Math.max(-tilt, 0) * 1.77;
    const p1 = middle - .34 + tilt * 2.1;
    const p2 = middle - 2.79 + tilt * 3.69;
    const b = [[.08,outer],
      [15.5,p1 - .11,31.1,p2 - 2.36,end,inner - .69],
      [end - .01,inner + .65],
      [31.1,p2 + 2.31,15.5,p1 + .37,.08,outer + .31]];
    const tone = fade(c,[0,0,49,0],[[0,'rgba(49,21,21,.68)'],[.45,'#451f1c'],[.74,'#4c2222'],[1,'#321417']]);
    fill(c, tone, b);
    c.save();
    clip(c, b);
    line(c, '#744341', 1.01, [[.81,outer + .22],[15.5,p1,31.1,p2,end - .76,inner]]);
    c.restore();
    c.restore();
  }

  // Recover skin and the tips of the hair locks hidden by the original
  // eyelash. Every patch stays inside the corresponding socket.
  function clearSocket(c, right) {
    const skin = fade(c,[0,197,0,232],[[0,'#facdad'],[.57,'#facfaf'],[1,'#facaa9']]);
    if (!right) {
      fill(c,skin,[[447.06,210.4],[450.68,208.21,451.12,206.22,451.65,203.19],
        [453.67,203.38,455.1,203.19,456.54,202.85],[457.29,201.86,459.72,202.66,461.44,199.81],
        [464.42,197.36,481.42,196.38,484.46,198.49],[484.81,202.22,485.12,204.76,484.35,205.06],
        [488.11,205.04,489.24,207.76,491.85,209.32],[494.46,211.12,495.36,213,493.82,217.2],
        [492.31,230.55,485.61,231.71,474.57,231.67],
        [457.33,231.56,451.45,219.82,447.06,210.4]]);
      haze(c,459.7,221.13,9.63,12.91,'240,164,140',.15);
      fill(c,'rgba(222,144,107,.31)',[[447.26,210.1],[454.85,206.52,459.63,202.8],[448.46,216.45]]);
      fill(c,'rgba(228,142,108,.32)',[[456.22,203.27],[461.32,199.82],[464.66,198.27],[458.94,204.99]]);
      fill(c,'#985446',[[457.96,201.25],[460.75,199.72],[459.9,201.45,458.25,202.98,456.1,204.05]]);
      fill(c,'#3a1b17',[[458.56,199.93],[457.95,202.53,456.83,203.28],
        [459.12,201.89,460.06,200.34,461.64,199.02],[460.27,201.33,457.73,203.74,455.74,204.81]]);
      fill(c,'rgba(209,118,88,.29)',[[484.15,201.7],[489.03,207.9],[487.16,211.98,482.69,212.84,478.44,213.25]]);
      fill(c,'#a95f4c',[[485.22,202.52],[489.34,205.52],[491.93,209.21],[487.94,211.68,481.27,212.71]]);
      fill(c,'#391916',[[484.42,200.42],[485.61,203.88,484.71,205.66],
        [483.78,208.04,482.29,209.66],[484.47,204.27,484.42,200.42]]);
      fill(c,'#391916',[[484.3,205.25],[487.8,203.87],[490.78,205.52,484.49,208.69,482.28,209.86],
        [485.59,207.04,487.93,205.33],[484.3,205.25]]);
      fill(c,'#361815',[[492.57,208.56],[486.1,211.93,476.83,213.49],
        [486.54,213.06,491.41,210.59,493.26,209.01]]);
    } else {
      fill(c,skin,[[524.11,202.14],[525.38,198.13,535.29,196.94,541.44,197.01],
        [548.28,196.96,550.04,197.32,552.45,198.01],
        [552.02,201.36,554.18,201.23,556.72,200.8],
        [560.68,200.54,563.76,201.89,564.96,204.07],[566.84,208.16,568.46,208.64,569.02,210.34],
        [566.53,217.67,560.45,227.02,554.85,229.65],
        [545.83,233.6,531.5,231.04,526.7,223.33],[523.83,218.26,522.91,207.85,524.11,202.14]]);
      haze(c,558.2,220.22,10.55,11.86,'237,139,106',.16);
      fill(c,'rgba(231,147,110,.39)',[[562.19,199.92],[567.76,214.09],[568.9,210.14]]);
      fill(c,'#421815',[[564.18,198.52],[566.56,204.01,568.71,210.33],
        [566.61,206.27,565.23,205.31,564.18,198.52]]);
      fill(c,'#a96451',[[552.62,199.36],[554.71,199.98],[553.86,202.2,552.53,203.53]]);
      fill(c,'#421815', [[552.35,198.79],[552.88,201.64,552.11,203.82],[554.71,202.34,555.46,198.65],
        [554.46,200.47,553.26,201.96],[553.4,200.22,552.35,198.79]]);
    }
  }

  // Curves have identical parameterization at full closure. Interpolating
  // corresponding control points keeps both lids joined at each corner.
  const morph = (a, b, v) => a.map((p, i) => [mix(p[0], b[i][0], v), mix(p[1], b[i][1], v)]);
  const through = p => [p[0], [...p[1], ...p[2], ...p[3]], [...p[4], ...p[5], ...p[6]]];
  const reverse = p => through(p.slice().reverse()).slice(1);
  function lids(s, right, shut) {
    const relax = Math.max(-s.eyeWide, 0);
    const widen = Math.max(s.eyeWide, 0);
    const scowl = Math.max(-s.browTilt, 0);
    const concern = Math.max(s.browTilt, 0);
    const outer = -5.53 + relax * 4.7 - widen * 1.7 - scowl * 1.9 + concern * 2.1;
    const inner = -1.53 + relax * 3.7 - widen * 1.62 + scowl * 3.06 - concern * 2.35;
    const top = 8.6 * relax - widen * 3.12;
    const bottom = relax * -1.81 + widen * 1.68 - s.squint * 7.86;
    const upper = [
      [-18.84,outer],[-15.2,-9.2 + top - scowl + concern * 2.8],
      [-7.5,-11.55 + top + scowl * 1.15 + concern],[-.7,-9.82 + top + scowl * 2.1],
      [6,-8.25 + top + scowl * 3.27 - concern * 1.5],
      [10.5,-5.65 + top * .84 + scowl * 3.45 - concern * 2.47],[14.22,inner]
    ];
    const lower = [
      upper[0],[-18.75,5.46 + bottom * .6],[-10.75,11.84 + bottom],[0,11.43 + bottom],
      [8.52,11.43 + bottom],[15.87,9.75 + bottom],upper[6]
    ];
    for (let i = 1; i < 6; i++) {
      upper[i][1] = Math.min(upper[i][1], lower[i][1] - 1.05);
    }
    const joy = clamp(s.squint * .68 + s.smile * .66);
    const closed = morph(
      [[-19,1.65],[-14.4,5.44],[-6.32,7.36],[0,7.43],[6,7.45],[11.46,6.08],[14.48,3.25]],
      [[-19,5.85],[-13.49,-.59],[-6.18,-2.08],[0,-1.68],[6,-1.23],[11.77,1.95],[14.48,5.18]], joy);
    const blink = ease(shut);
    return {upper: morph(upper, closed, blink), lower: morph(lower, closed, blink), blink};
  }

  function paintIris(c, s, right, image) {
    c.save();
    const side = right ? -1 : 1;
    const size = 1 - Math.max(0, s.eyeWide) * .168;
    c.translate(side * s.gazeX * 6.87, s.gazeY * 4.63 - .12);
    c.scale(size * (1 - .082 * Math.abs(s.gazeX)), size);
    const edge = [[0,-13.4],[6.63,-13.4,10.48,-8.94,10.36,-1.7],
      [10.18,7.83,6.79,12.36,.35,12.37],[-6.12,12.37,-10.51,6.25,-10.51,-.94],
      [-10.51,-8.9,-7.66,-13.47,0,-13.4]];
    fill(c, '#162023', edge);
    c.save();
    c.scale(.87,.92);
    clip(c, edge);
    const emerald = fade(c,[0,-12,0,12],[
      [0,'#12232a'],[.35,right ? '#245147' : '#294539'],[.59,'#34845d'],[.9,'#7bc987'],[1,'#aeeb9d']]);
    c.fillStyle = emerald;
    c.fillRect(-12,-15,24,30);
    fill(c, '#67be88', [[-10,3.44],[0,-1.76],[10,3.74],[10,12],[-10,12]]);
    fill(c, '#a9e19e', [[-8,9.14],[0,4.39],[8,9.18],[6,14],[-6,14]]);
    oval(c, '#14161c', .1, .14, 2.91, 4.48);
    oval(c, '#313331', -.14, -.04, 1.84, 3.26);
    c.restore();
    // Preserve the original eye color, flecks and vertical pupils. The
    // painted rim above fills in the texture exposed by a downward glance.
    if (image && image.width && image.height) {
      c.save();
      const core = right ?
        [[-8.63,-7.91],[-3.76,-10.83,4.57,-8.31,8.29,-4.88],[10.1,2.83,6.1,11.26,2.04,11.34],
          [-.41,11.54],[-6.45,11.36,-10.3,1.48,-8.63,-7.91]] :
        [[-8.52,-8.93],[-3.82,-10.53,5.23,-7.67,8.67,-4.3],[9.59,2.6,6.25,10.51,3.29,11.04],
          [.34,11.41],[-6.69,10.69,-9.68,1.41,-8.52,-8.93]];
      clip(c, core);
      const x = right ? 542.91 : 475.52;
      const y = right ? 217.24 : 217.2;
      const sx = image.width / 1024, sy = image.height / 1536;
      c.scale(side, 1);
      c.drawImage(image, (x - 11) * sx, (y - 12) * sy, 22 * sx, 25 * sy, -11,-12,22,25);
      c.restore();
    }
    const glintX = right ? 6.06 : -6.11;
    const glintY = right ? -5.24 : -5.58;
    haze(c, glintX, glintY, 3.7, 3.57, '215,245,255', .14);
    oval(c, right ? '#fffdfb' : '#eef8fe', glintX, glintY, 2.24, 2.36, -.09);
    c.restore();
  }

  function paintCrease(c, upper, blink, right) {
    const y = upper[3][1] - 7.94 + blink * .47;
    const inside = upper[5][1] - 6.89 - blink * 1.7;
    const outer = upper[1][1] - 8.35 + blink * 1.61;
    c.save();
    if (!right) clip(c,[[-14.01,-25],[7.87,-25],[7.74,-12],[5.11,-5.34],[1.31,-3.12],[18,-3.61],[20,12],[-20,12]]);
    const loss = 1 - .52 * blink;
    c.globalAlpha *= loss;
    fill(c, 'rgba(192,106,84,.35)', [[-6.3,outer],[6.8,y - 3.02,12.76,inside - .05],[12.7,inside + 1.37],
      [5.39,y - .82,-6.3,outer]]);
    fill(c, 'rgba(112,57,42,.87)', [[-9.8,outer + .35],[-2.7,y - 1.27,7.82,y - .23,12.98,inside + 1.68],
      [6.44,y + .86,-2.69,y - .1,-9.8,outer + .35]]);
    c.restore();
  }

  function paintLashes(c, upper, lower, blink) {
    const ink = fade(c, [-19,0,15,0], [[0,'#23171b'],[.35,'#100f14'],[.78,'#1a1819'],[1,'#231415']]);
    const y = upper[0][1];
    const end = upper[6][1];
    const thickness = [2.34,5.98,5.25,4.25,3.57,2.34,.04];
    const rim = upper.map(([x,v],i) => [x,v - thickness[i] * (1 - .43 * blink)]);
    rim[0][0] -= .9;
    rim[6][0] += 2.95 - 1.22 * blink;
    rim[6][1] += 2.59 - blink * 2.7;
    const base = upper.slice();
    base[6] = rim[6];
    base[5] = [base[5][0] + .36, base[5][1] + .44];
    const corner = morph(
      [[-18.8,4.51],[-17.42,8.61],[-15.43,11.73],[-21.42,4.41],[-22.6,-2.32],[-28,-1.42],[-24.75,-1.99]],
      [[-19.11,.18],[-19.59,.18],[-20.45,-.21],[-22.46,-.82],[-24.15,-2.55],[-25.24,-5.47],[-22.54,-2.17]],blink)
      .map(([x,h]) => [x,h+y]);
    fill(c, ink, [...through(rim),...reverse(base),
      [...corner[0],...corner[1],...corner[2]],
      [...corner[3],...corner[4],...corner[5]],[...corner[6],...rim[0]]]);
    const at = t => {
      const k = 1 - t;
      const q = [k*k*k,3*k*k*t,3*k*t*t,t*t*t];
      return [0,1].map(axis => q.reduce((sum,w,i)=>sum + w * rim[i][axis],0));
    };
    const lash = (t,r,h,back) => {
      const a = at(t-r), b = at(t+r), [x,v] = at(t);
      fill(c,ink,[[a[0],a[1]+1.05],[x-.22,v-.16,x-back,v-h],
        [x+.49,v-.51,b[0],b[1]+.62]]);
    };
    lash(.15,.142,2.5 + .82 * blink,3.43 - 1.5 * blink);
    lash(.4,.144,2.84 + .44 * blink,1.81 - .9 * blink);
    if (blink < .94) {
      c.save();
      c.globalAlpha *= 1 - blink;
      const fall = upper[5][1];
      fill(c, ink,[[8.21,fall - 2.06],[12.79,fall - 2.36,16.24,end - 3.45,17.28,end - 1.96],
        [12.45,end - 4.15,10.96,fall + .27,8.21,fall - 2.06]]);
      const bottom = lower[3][1];
      fill(c, '#703c36', [[-9.05,bottom - 1.1],[-4.16,bottom + .48,4.79,bottom -.28,7.67,bottom - 1.24],
        [4.39,bottom + .72,-5.83,bottom + 1.22,-9.05,bottom - 1.1]]);
      oval(c,'#a96957',-9.88,bottom - 1.37,.64,.32,.3);
      c.restore();
    }
  }

  function paintSclera(c, s, right, image, upper, lower) {
    c.save();
    clip(c, [...through(upper),...reverse(lower)]);
    c.fillStyle = fade(c,[-1,-13,1,12],[[0,'#e4c6c2'],[.38,'#f9efe9'],[.82,'#fffaf4'],[1,'#fff4e8']]);
    c.fillRect(-21,-17,42,34);
    const shade = upper.map(([x,y]) => [x,y + 4.26]);
    fill(c, '#c6a4a1', [[-20,-18],[17,-17],shade[6],...reverse(shade),[-22,shade[0][1]]]);
    paintIris(c, s, right, image);
    // Tint only the upper band so catchlights stay white.
    if (upper[3][1] > -8 || s.gazeY > .5) {
      const shadow = upper.map(([x,y]) => [x,y + 2.74]);
      const strength = .1 * Math.max(clamp((upper[3][1] + 8) * .45),clamp(s.gazeY * 2 - 1));
      fill(c, 'rgba(41,19,29,' + strength + ')', [[-21,-17],[18,-17],shadow[6],...reverse(shadow),[-21,shadow[0][1]]]);
    }
    c.restore();
  }
  function paintEye(c, s, right, image, trackOnly) {
    c.save();
    if (!trackOnly) clearSocket(c, right);
    c.translate(right ? 542.91 : 475.52, right ? 217.16 : 217.3);
    c.scale(right ? -1 : 1,1);
    if (trackOnly) {
      // Keep the original lashes, crease and brows in a gaze-only pose.
      const upper = right ?
        [[-18.41,-5.75],[-14.95,-9.22],[-9.19,-11.1],[0,-10.25],[5.94,-9.54],[9.37,-7.5],[11.69,-4.05]] :
        [[-18.98,-5.41],[-15.35,-9.5],[-8.32,-11.27],[0,-9.69],[5.92,-8.31],[9.55,-6.97],[12.59,-3.38]];
      const lower = right ?
        [upper[0],[-18.42,6.39],[-8.55,11.84],[-.22,11.48],[10.09,11.45],[14.45,7.39],upper[6]] :
        [upper[0],[-18.67,6.61],[-8.47,11.91],[.07,11.49],[10.33,11.41],[14.35,8.48],upper[6]];
      paintSclera(c, s, right, image, upper, lower);
    } else {
      const {upper, lower, blink} = lids(s, right, right ? s.blinkRight : s.blinkLeft);
      paintCrease(c, upper, blink, right);
      if (blink < .9998) paintSclera(c, s, right, image, upper, lower);
      paintLashes(c,upper,lower,blink);
    }
    c.restore();
  }

  function paintMouth(c,s) {
    c.save();
    c.translate(509.86,266.78);
    const skin = fade(c,[-1,-2.8,1,3.62],[[0,'#fbd0b0'],[.45,'#fbcfb0'],[1,'#facbae']]);
    oval(c, skin, 0, -.28, 15.7, 2.73);
    const round = s.round;
    const width = (12.04 + s.mouthWidth * 6.87) * (1 - .4 * round);
    const open = s.mouthOpen;
    const height = open * (13.59 + 1.75 * round);
    const smile = s.smile * (1 - round * .79);
    const rise = -3.92 * smile + .12 * height - .61;
    const twist = s.smirk * 2.55 * (1 - .37 * round);
    const left = [-width,rise + twist];
    const right = [width,rise - twist];
    const center = .79 * smile - .195 * open;
    const ink = fade(c,[-width,0,width,0],[
      [0,'#4c2423'],[.33,'#63312b'],[.54,'#743c38'],[.84,'#592b27'],[1,'#45231d']]);
    const jaw = center + height * .74;
    haze(c,0,jaw + 1.12,width * .84,2.93,'221,110,93',.12 + .07 * open);
    if (open > .02) {
      const midTop = center - height * .26;
      const roundness = .47 + round * .17;
      const inner = .74 + round * .26;
      const upper = [left,[-width * inner,left[1] - round * height * .3 + smile * height * .164],[-width * roundness,midTop],
        [0,midTop],[width * roundness,midTop],[width * inner,right[1] - round * height * .3 + smile * height * .164],right];
      const lower = [left,[-width * (.81 + .19 * round),left[1] + height * (.29 + round * .15)],
        [-width * roundness,jaw],[0,jaw],[width * roundness,jaw],
        [width * (.81 + .19 * round),right[1] + height * (.29 + round * .15)],right];
      const mouth = [...through(upper),...reverse(lower)];
      c.save();
      clip(c, mouth);
      c.fillStyle = fade(c,[0,midTop,0,jaw],[[0,'#521e28'],[.29,'#85343e'],[.85,'#b75459'],[1,'#ce6d6c']]);
      c.fillRect(-21,-12,42,30);
      const tip = midTop + height * (.53 - s.tongue * .53);
      const radius = width * (.72 - .31 * s.tongue);
      const tongue = fade(c,[0,tip,0,jaw],[[0,'#ed8c8a'],[1,'#ffaba1']]);
      fill(c,tongue,[[-radius,jaw + .26],[-radius,tip + 1,-radius * .61,tip,0,tip],
        [radius * .85,tip,radius,tip + 1.3,radius,jaw + .31],[radius,jaw + 3],[-radius,jaw + 3]]);
      if (s.tongue > .18) {
        line(c,'rgba(186,70,67,.61)',.45,[[.02,tip + .82],[.2,tip + 1.43,-.09,tip + height * .36]]);
      }
      if (s.teeth > .01) {
        const depth = Math.min(height * 1.14, 3.09 + height * .055) * s.teeth;
        const toothLine = upper.map(([x,y]) => [x,y + depth]);
        fill(c,fade(c,[0,midTop,0,midTop + depth],[[0,'#dcc4bf'],[.72,'#fff9f1'],[1,'#fffdf9']]),
          [[-21,-13],[21,-13],[21,2],toothLine[6],...reverse(toothLine),[-21,2]]);
      }
      c.restore();
      line(c, ink, .82, mouth);
      line(c, 'rgba(93,37,38,.49)', .42, through(upper));
    } else {
      const l = left[1], r = right[1];
      fill(c,ink,[[left[0],l - .41],[-width * .64,mix(l,center,.88),-width * .34,center - .61,-.66,center - .18],
        [-.99,center + .29],[-width * .75,center + .5,-width - .31,l + .89,left[0],l + .31]]);
      fill(c,ink,[[right[0],r - .41],[width * .64,mix(r,center,.88),width * .34,center - .61,.66,center - .18],
        [.99,center + .29],[width * .75,center + .5,width + .31,r + .89,right[0],r + .31]]);
    }
    for (const [x,y] of [left,right]) {
      oval(c,ink,x,y,.47 + .16 * Math.abs(smile),.52);
      haze(c,x,y + .12,2.29,1.48,'173,84,62',.15 + .15 * Math.abs(smile));
    }
    if (open > .17) haze(c,-.71,jaw + 1.72,3.11,.81,'255,246,218',.56);
    c.restore();
  }

  function paintCheeks(c, amount) {
    c.save();
    c.globalAlpha *= amount;
    for (const side of [-1,1]) {
      c.save();
      c.translate(509.07 + side * 36.1,237.66);
      haze(c,0,0,18,8.4,'251,92,101',.41,-side * .12);
      haze(c,0,.28,12.73,5.73,'241,113,116',.31,-side * .12);
      for (let i = -2; i < 3; i++) {
        const d = i * 3.44, h = i * i * .35;
        line(c,'rgba(211,82,73,.45)',.75,[[d - 1.29,2.06 - h],[d + 1.17,-1.81 + h * .4]]);
      }
      oval(c,'rgba(255,242,217,.63)',side * 6.48,-2.94,1.34,.6,.08);
      oval(c,'rgba(255,237,216,.45)',side * 9.15,-2.74,.57,.38);
      c.restore();
    }
    haze(c,509.5,235.88,12.4,3.16,'240,116,93',.15);
    c.restore();
  }

  // At the neutral boundary each complete feature fades in as one layer.
  // Use a small reusable canvas to keep tiny changes from popping on/off.
  const caches = new WeakMap();
  function buffer(c, w, h) {
    let b;
    if (typeof OffscreenCanvas !== 'undefined') b = new OffscreenCanvas(w,h);
    else if (typeof document !== 'undefined') b = document.createElement('canvas');
    else if (c.canvas && c.canvas.constructor) b = new c.canvas.constructor(w,h);
    if (!b) return null;
    b.width = w;
    b.height = h;
    return b.getContext('2d',{willReadFrequently:true});
  }

  function feature(c, key, stamp, image, x, y, w, h, amount, paint) {
    if (amount === 0) return;
    let layers = caches.get(c);
    if (!layers) {
      layers = Object.create(null);
      caches.set(c, layers);
    }
    let item = layers[key];
    if (!item) {
      // Match the TTA texture density, even at enlarged camera scales.
      const layer = buffer(c,w*2,h*2);
      if (!layer) {
        paint(c);
        return;
      }
      item = layers[key] = {layer};
    }
    if (item.stamp !== stamp || image !== item.image) {
      const layer = item.layer;
      layer.setTransform(1,0,0,1,0,0);
      layer.clearRect(0,0,layer.canvas.width,layer.canvas.height);
      layer.setTransform(2,0,0,2,-x*2,-y*2);
      paint(layer);
      item.stamp = stamp;
      item.image = image;
    }
    c.save();
    c.globalAlpha *= ease(amount);
    c.drawImage(item.layer.canvas,x,y,w,h);
    c.restore();
  }

  function draw(ctx, cfg, image) {
    const s = resolve(cfg);
    const gaze = Math.max(Math.abs(s.gazeX), Math.abs(s.gazeY));
    const movement = Math.max(Math.abs(s.eyeWide), s.squint, Math.abs(s.browTilt));
    const lip = Math.max(Math.abs(s.mouthWidth), Math.abs(s.smile), Math.abs(s.smirk), s.round, s.mouthOpen * 1.9);
    if (!(gaze || movement || s.blinkLeft || s.blinkRight || s.browLeft || s.browRight || s.blush || lip)) return;
    ctx.save();
    try {
      const gazeStamp = [s.gazeX,s.gazeY,s.eyeWide].join('/');
      for (const right of [false,true]) {
        const height = right ? s.browRight : s.browLeft;
        const brow = Math.max(Math.abs(height),Math.abs(s.browTilt));
        const blink = right ? s.blinkRight : s.blinkLeft;
        const side = right ? 'R' : 'L';
        const x = right ? 518 : 444;
        feature(ctx,'brow'+side,height+'/'+s.browTilt,image,right ? 518 : 443,174,58,31,brow / .15,
          c => paintBrow(c,s,right,image));
        const dynamic = Math.max(movement,blink) / .2;
        if (dynamic < 1) feature(ctx,'gaze'+side,gazeStamp,image,x,193,56,40,gaze / .09,
          c => paintEye(c,s,right,image,true));
        const eyeStamp = [gazeStamp,s.browTilt,s.squint,s.smile,blink].join('/');
        feature(ctx,'eye'+side,eyeStamp,image,x,193,56,40,dynamic,c => paintEye(c,s,right,image,false));
      }
      if (s.blush) feature(ctx,'blush',s.blush,image,453,226,113,24,1,c => paintCheeks(c,s.blush));
      const mouthStamp = [s.mouthWidth,s.smile,s.smirk,s.mouthOpen,s.round,s.teeth,s.tongue].join('/');
      feature(ctx,'mouth',mouthStamp,image,485,255,50,30,lip / .14,c => paintMouth(c,s));
    } finally {
      ctx.restore();
    }
  }
  host.IrisFace = Object.freeze({
    draw, resolve, controls: Object.freeze(controls), presets: choices(poses), visemes: choices(phonemes)
  });
})(typeof window !== 'undefined' ? window : globalThis);
