// Petit moteur de diagrammes "dessinés à la main" (roughjs) -> SVG autonome.
const rough = require('roughjs');
const gen = rough.generator();

const FONT = `'Segoe Print','Bradley Hand','Chalkboard SE','Comic Sans MS','Comic Relief',cursive`;
const C = {
  blue: ['#1971c2', '#a5d8ff'], green: ['#2f9e44', '#b2f2bb'], yellow: ['#f08c00', '#ffec99'],
  cyan: ['#0c8599', '#99e9f2'], purple: ['#6741d9', '#d0bfff'], orange: ['#e8590c', '#fff4e6'],
  red: ['#e03131', '#fff5f5'], grey: ['#868e96', '#f1f3f5'], lgreen: ['#2f9e44', '#ebfbee'],
  ink: ['#1b1f23', '#ffffff'],
};
let seed = 7;
const nextSeed = () => (seed += 11);

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function toSvg(drawable, dash) {
  return gen
    .toPaths(drawable)
    .map((p) => {
      const d = dash && p.stroke && p.stroke !== 'none' ? ` stroke-dasharray="${dash}"` : '';
      return `<path d="${p.d}" stroke="${p.stroke}" stroke-width="${p.strokeWidth}" fill="${p.fill || 'none'}"${d} stroke-linecap="round" stroke-linejoin="round"/>`;
    })
    .join('');
}

function rrectPath(x, y, w, h, r) {
  return `M${x + r} ${y} L${x + w - r} ${y} Q${x + w} ${y} ${x + w} ${y + r} L${x + w} ${y + h - r} Q${x + w} ${y + h} ${x + w - r} ${y + h} L${x + r} ${y + h} Q${x} ${y + h} ${x} ${y + h - r} L${x} ${y + r} Q${x} ${y} ${x + r} ${y} Z`;
}

function text(x, y, str, o = {}) {
  const { size = 16, weight = 'normal', fill = '#1b1f23', anchor = 'middle', italic = false, lh = 1.3 } = o;
  const lines = String(str).split('\n');
  const tspans = lines
    .map((l, i) => `<tspan x="${x}" dy="${i === 0 ? 0 : size * lh}">${esc(l)}</tspan>`)
    .join('');
  return `<text x="${x}" y="${y}" font-family="${FONT}" font-size="${size}" font-weight="${weight}" font-style="${italic ? 'italic' : 'normal'}" fill="${fill}" text-anchor="${anchor}">${tspans}</text>`;
}

// texte multi-lignes centré verticalement autour de cy
function block(cx, cy, lines, o = {}) {
  const size = o.size || 16;
  const lh = o.lh || 1.3;
  const n = lines.length;
  const start = cy - ((n - 1) * size * lh) / 2 + size * 0.33;
  return text(cx, start, lines.join('\n'), o);
}

function group(x, y, w, h, color, label, o = {}) {
  const [stroke, fill] = C[color];
  const d = gen.path(rrectPath(x, y, w, h, 14), {
    stroke, fill, fillStyle: 'solid', strokeWidth: 2, roughness: 1.1, seed: nextSeed(),
  });
  return toSvg(d, o.dashed ? '9 8' : null) + (label ? text(x + 20, y + 30, label, { size: 16, fill: stroke, anchor: 'start', italic: true }) : '');
}

// boîte avec titre gras + lignes de détail
function node(x, y, w, h, color, title, lines = [], o = {}) {
  const [stroke, fill] = C[color];
  const d = gen.path(rrectPath(x, y, w, h, 10), {
    stroke, fill: o.fill || fill, fillStyle: 'solid', strokeWidth: 2.2, roughness: 1.2, seed: nextSeed(),
  });
  const all = [title, ...lines];
  const tsz = o.titleSize || 19;
  const dsz = o.size || 15;
  const lh = 1.32;
  const total = tsz + lines.length * dsz * lh;
  let ty = y + h / 2 - total / 2 + tsz * 0.8;
  let out = toSvg(d, o.dashed ? '9 8' : null) + text(x + w / 2, ty, title, { size: tsz, weight: 'bold', fill: o.titleFill || '#1b1f23' });
  ty += tsz * 0.35;
  for (const l of lines) {
    ty += dsz * lh;
    out += text(x + w / 2, ty, l, { size: dsz, italic: true, fill: o.textFill || '#2b2f33' });
  }
  void all;
  return out;
}

function cylinder(x, y, w, h, color, title, lines = [], o = {}) {
  const [stroke, fill] = C[color];
  const ry = 22;
  const body = `M${x} ${y + ry} L${x} ${y + h - ry} A${w / 2} ${ry} 0 0 0 ${x + w} ${y + h - ry} L${x + w} ${y + ry} Z`;
  const opts = { stroke, fill, fillStyle: 'solid', strokeWidth: 2.2, roughness: 1.1 };
  let out = toSvg(gen.path(body, { ...opts, seed: nextSeed() }));
  out += toSvg(gen.ellipse(x + w / 2, y + ry, w, ry * 2, { ...opts, seed: nextSeed() }));
  const sz = o.size || 15;
  const lh = 1.32;
  const bodyTop = y + ry * 2;
  const total = 20 + lines.length * sz * lh;
  let ty = bodyTop + (h - ry * 3 - total) / 2 + 18;
  out += text(x + w / 2, ty, title, { size: 20, weight: 'bold' });
  for (const l of lines) {
    ty += sz * lh + (l === lines[0] ? 4 : 0);
    out += text(x + w / 2, ty, l, { size: sz, italic: true });
  }
  return out;
}

function arrow(points, color, o = {}) {
  const stroke = C[color] ? C[color][0] : color;
  const opts = { stroke, strokeWidth: 2.2, roughness: 0.9 };
  let out = toSvg(gen.linearPath(points, { ...opts, seed: nextSeed() }), o.dashed ? '8 8' : null);
  const [x2, y2] = points[points.length - 1];
  const [x1, y1] = points[points.length - 2];
  const a = Math.atan2(y2 - y1, x2 - x1);
  const L = 13;
  const sp = Math.PI / 7;
  const h1 = [x2 - L * Math.cos(a - sp), y2 - L * Math.sin(a - sp)];
  const h2 = [x2 - L * Math.cos(a + sp), y2 - L * Math.sin(a + sp)];
  out += toSvg(gen.linearPath([h1, [x2, y2], h2], { stroke, strokeWidth: 2.2, roughness: 0.4, seed: nextSeed() }));
  return out;
}

function badge(cx, cy, n, color) {
  const [stroke] = C[color];
  return (
    `<circle cx="${cx}" cy="${cy}" r="15" fill="${stroke}"/>` +
    text(cx, cy + 6, n, { size: 17, weight: 'bold', fill: '#fff' })
  );
}

function label(x, y, str, color, o = {}) {
  const fill = C[color] ? C[color][0] : color;
  return text(x, y, str, { size: o.size || 15, italic: true, fill, anchor: o.anchor || 'middle' });
}

function note(x, y, w, h, color, str, o = {}) {
  const [stroke, fill] = C[color];
  const d = gen.path(rrectPath(x, y, w, h, 12), { stroke, fill, fillStyle: 'solid', strokeWidth: 2, roughness: 1, seed: nextSeed() });
  return toSvg(d) + text(x + w / 2, y + h / 2 + 5, str, { size: o.size || 16, italic: true, fill: stroke });
}

function legendItem(x, y, n, color, title, desc) {
  return (
    badge(x + 15, y - 6, n, color) +
    text(x + 40, y, title, { size: 18, weight: 'bold', anchor: 'start' }) +
    text(x + 160, y, desc, { size: 15, italic: true, anchor: 'start', fill: '#3a3f44' })
  );
}

function svg(w, h, title, subtitle, body) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${esc(title)}">
<title>${esc(title)}</title>
<rect width="${w}" height="${h}" fill="#fdfcf9"/>
${text(50, 68, title, { size: 38, anchor: 'start' })}
${text(50, 104, subtitle, { size: 18, anchor: 'start', italic: true, fill: '#5b6670' })}
${body}
</svg>
`;
}

module.exports = { C, gen, toSvg, text, block, group, node, cylinder, arrow, badge, label, note, legendItem, svg, esc, rrectPath, nextSeed };
