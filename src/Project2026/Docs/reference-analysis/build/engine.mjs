// Расчётное ядро схем уровней: растеризация, пути, экспозиция, проверки, SVG.
// Поле 50×28 клеток, начало слева сверху. Пути по правилам BuildNavFieldsSystem:
// 8 соседей, цена 10/14, без срезания углов, отдельно для тел шириной 1, 2, 3.
export const label = (l, i) => l.oh ? '' + (i + 1) : 'ABCDEFG'[i];
// Доход уровня: 150 золота на слот до седьмого, дальше 45. Полная застройка слота стоит около 214.
export const FULL = 214, gold = n => 150 * Math.min(n, 7) + 45 * Math.max(0, n - 7);
export const W = 50, H = 28, RANGE = 7, C = 12;
const at = (x, y) => x + y * W, inside = (x, y) => x >= 0 && y >= 0 && x < W && y < H;
const pts = s => s.trim().split(/\s+/).map(p => p.split(',').map(Number));

export function raster(l) {
  const road = new Uint8Array(W * H), spawn = new Uint8Array(W * H), castle = new Uint8Array(W * H), slot = new Uint8Array(W * H);
  const fill = (a, x, y, w, h, v = 1) => { for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) if (inside(i, j)) a[at(i, j)] = v; };
  const ell = (x, y, rx, ry, v) => { for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) if (((i - x) / rx) ** 2 + ((j - y) / ry) ** 2 <= 1) road[at(i, j)] = v; };
  for (const [op, ...a] of l.ops) {
    if (op === 'area') fill(road, ...a);
    else if (op === 'hole') fill(road, ...a, 0);
    else if (op === 'disc') ell(...a, 1);
    else if (op === 'pit') ell(...a, 0);
    else { // ширина дороги и ломаная
      const p = pts(a[0]), r = (op - 1) >> 1;
      for (let k = 0; k < Math.max(1, p.length - 1); k++) {
        const [x0, y0] = p[k], [x1, y1] = p[k + 1] ?? p[k], n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0), 1);
        for (let t = 0; t <= n; t++) fill(road, Math.round(x0 + (x1 - x0) * t / n) - r, Math.round(y0 + (y1 - y0) * t / n) - r, op, op);
      }
    }
  }
  for (const s of l.spawns) { fill(spawn, ...s); fill(road, ...s); }
  fill(castle, ...l.castle, 10, 4); for (let i = 0; i < W * H; i++) if (castle[i]) road[i] = 0;
  const m = { road, spawn, castle, slot };
  if (l.carve) for (const [x, y] of l.slots) fill(road, x, y, 2, 2, 0);
  return m;
}
const bad = (m, x, y) => { for (const [i, j] of [[x, y], [x + 1, y], [x, y + 1], [x + 1, y + 1]]) if (!inside(i, j) || m.road[at(i, j)] || m.castle[at(i, j)] || m.spawn[at(i, j)] || m.slot[at(i, j)]) return true; return false; };
export function gap(m, x, y) { let g = 99; for (let j = y - 3; j < y + 5; j++) for (let i = x - 3; i < x + 5; i++) if (inside(i, j) && m.road[at(i, j)]) g = Math.min(g, Math.max(x - i, i - x - 1, y - j, j - y - 1) - 1); return g; }
export function snapSlots(l, m) {
  return l.slots.map(([x, y]) => {
    let b = null, bd = 1e9;
    for (let j = 0; j < H - 1; j++) for (let i = 0; i < W - 1; i++) { const d = Math.hypot(i - x, j - y); if (d < bd && d <= 6 && !bad(m, i, j) && gap(m, i, j) <= 1) { b = [i, j]; bd = d; } }
    if (!b) throw Error(`№${l.n}: слот ${x},${y} некуда поставить`);
    for (const [i, j] of [[0, 0], [1, 0], [0, 1], [1, 1]]) m.slot[at(b[0] + i, b[1] + j)] = 1;
    return b;
  });
}
// Кратчайший путь тела size×size от клетки до касания замка. Угол тела: левая верхняя клетка.
export function path(m, from, size = 1, avoid) {
  const free = (x, y) => { for (let j = 0; j < size; j++) for (let i = 0; i < size; i++) { const a = x + i, b = y + j; if (!inside(a, b) || !m.road[at(a, b)]) return false; if (avoid && a >= avoid[0] && b >= avoid[1] && a < avoid[0] + avoid[2] && b < avoid[1] + avoid[3]) return false; } return true; };
  const goal = (x, y) => { for (let k = 0; k < size; k++) for (const [a, b] of [[x + k, y - 1], [x + k, y + size], [x - 1, y + k], [x + size, y + k]]) if (inside(a, b) && m.castle[at(a, b)]) return true; return false; };
  let [sx, sy] = from; if (!free(sx, sy)) { let bd = 99, b; for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const d = Math.hypot(i - sx, j - sy); if (d < bd && free(i, j)) { bd = d; b = [i, j]; } } if (!b || bd > 4) return null; [sx, sy] = b; }
  const dist = new Float64Array(W * H).fill(1e9), prev = new Int32Array(W * H).fill(-1), dir = new Int8Array(W * H).fill(-1), done = new Uint8Array(W * H);
  const D = [[1, 0], [0, 1], [-1, 0], [0, -1], [1, 1], [-1, 1], [-1, -1], [1, -1]], heap = [[0, at(sx, sy)]]; dist[at(sx, sy)] = 0;
  const push = e => { heap.push(e); let i = heap.length - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
  const pop = () => { const r = heap[0], e = heap.pop(); if (heap.length) { heap[0] = e; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[i][0] <= heap[c][0]) break; [heap[c], heap[i]] = [heap[i], heap[c]]; i = c; } } return r; };
  while (heap.length) {
    const [, u] = pop(); if (done[u]) continue; done[u] = 1; const x = u % W, y = (u / W) | 0;
    if (goal(x, y)) { const c = []; for (let v = u; v >= 0; v = prev[v]) c.unshift([v % W, (v / W) | 0]); return { cells: c, len: Math.round(dist[u] / 10), size }; }
    D.forEach(([dx, dy], k) => {
      const a = x + dx, b = y + dy; if (!free(a, b) || (dx && dy && (!free(a, y) || !free(x, b)))) return;
      const nd = dist[u] + (dx && dy ? 14 : 10) + (dir[u] >= 0 && dir[u] !== k ? 0.01 : 0), v = at(a, b);
      if (nd < dist[v] - 1e-9) { dist[v] = nd; prev[v] = u; dir[v] = k; push([nd, v]); }
    });
  }
  return null;
}
export const sees = (s, c, off = 0) => Math.hypot(c[0] + .5 + off - s[0] - 1, c[1] + .5 + off - s[1] - 1) <= RANGE;
export const overlap = (a, b, routes) => { let n = 0, u = 0; for (const r of routes) for (const c of r.cells) { const o = (r.size - 1) / 2, p = sees(a, c, o), q = sees(b, c, o); n += p && q; u += p || q; } return u ? n / u : 0; };
const near = (c, r, d) => r.cells.some(e => Math.max(Math.abs(e[0] - c[0]), Math.abs(e[1] - c[1])) <= d);

// Клетки дороги вплотную к замку, до которых можно дойти от спавна: враг может встать на любую и бить замок.
export function contact(l, m) {
  const seen = new Uint8Array(W * H), q = [], [cx, cy] = l.castle;
  for (let i = 0; i < W * H; i++) if (m.spawn[i]) { seen[i] = 1; q.push(i); }
  for (let k = 0; k < q.length; k++) { const x = q[k] % W, y = (q[k] / W) | 0; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const i = x + a, j = y + b; if (inside(i, j) && m.road[at(i, j)] && !seen[at(i, j)]) { seen[at(i, j)] = 1; q.push(at(i, j)); } } }
  return q.map(i => [i % W, (i / W) | 0]).filter(([x, y]) => x >= cx - 1 && x <= cx + 10 && y >= cy - 1 && y <= cy + 4);
}
export function solve(l) {
  const m = raster(l), slots = snapSlots(l, m), errs = [];
  const starts = l.starts ?? l.spawns.map((s, i) => ({ at: [s[0] + (s[2] >> 1), s[1] + (s[3] >> 1)], name: l.names?.[i] ?? (l.spawns.length > 1 ? `Вход ${i + 1}` : 'Вход') }));
  const routes = [];
  for (const s of starts) {
    const p = path(m, s.at, 1, s.avoid); if (!p) { errs.push(`нет пути «${s.name}»`); continue; }
    routes.push({ ...p, name: s.name, alt: !!s.avoid });
    for (const size of [2, 3]) {
      const q = path(m, s.at, size, s.avoid); if (!q) errs.push(`тело ${size}×${size} не проходит «${s.name}»`);
      else if (size === 2 && Math.abs(q.len - p.len) > 5) routes.push({ ...q, name: `${s.name}: крупные`, big: true });
    }
  }
  if (errs.length && !routes.length) return { m, slots, errs, routes };
  const see = slots.map(s => routes.map(r => r.cells.filter(c => sees(s, c, (r.size - 1) / 2)).length));
  const expo = see.map(v => v.reduce((a, b) => a + b, 0) / routes.length), total = expo.reduce((a, b) => a + b, 0), share = expo.map(e => e / total);
  if (!l.oh && (slots.length < 3 || slots.length > 7)) errs.push('слотов ' + slots.length);
  share.forEach((s, i) => { if (s > .5 || (l.oh ? Math.max(...see[i]) < 2 : s < .4 / slots.length)) errs.push(`слот ${label(l, i)} даёт ${(s * 100).toFixed(1)} %`); });
  if (!l.oh) slots.forEach((a, i) => slots.forEach((b, k) => { if (k > i && Math.hypot(a[0] - b[0], a[1] - b[1]) < 8 && overlap(a, b, routes) > .8) errs.push(`слоты ${label(l, i)} и ${label(l, k)} видят одно и то же`); }));
  const blind = contact(l, m).filter(c => !slots.some(s => sees(s, c)));
  if (blind.length) errs.push(`у замка вне дальности башен клеток: ${blind.length}, например ${blind[0]}`);
  const paid = gold(slots.length) / FULL, top = [...expo].sort((a, b) => b - a), funded = top.reduce((a, e, i) => a + e * Math.max(0, Math.min(1, paid - i)), 0);
  const dirs = l.spawns.length;
  if (dirs >= 3) {
    const main = routes.filter(r => !r.big && !r.alt), own = main.map(r => r.cells.filter(c => !main.some(o => o !== r && near(c, o, 3))));
    slots.forEach((s, i) => { if (own.every(o => o.filter(c => sees(s, c)).length >= 3)) errs.push(`слот ${label(l, i)} видит все дороги`); });
    if (l.ring) main.forEach((r, i) => { if (!slots.some((s, k) => see[k][routes.indexOf(r)] >= 3)) errs.push(`сторону «${r.name}» не видит никто`); });
  }
  // зона защитников и точка призыва: по близости к замку
  const dist = new Int16Array(W * H).fill(-1), q = []; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (m.road[at(x, y)] && [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => inside(x + a, y + b) && m.castle[at(x + a, y + b)])) { dist[at(x, y)] = 0; q.push([x, y]); }
  for (let k = 0; k < q.length; k++) { const [x, y] = q[k]; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const i = x + a, j = y + b; if (inside(i, j) && m.road[at(i, j)] && dist[at(i, j)] < 0) { dist[at(i, j)] = dist[at(x, y)] + 1; q.push([i, j]); } } }
  const [d0, d1] = l.def ?? (l.ring ? [3, 6] : [4, 13]), def = dist.map((d, i) => +(d >= d0 && d <= d1 && !m.spawn[i])), psp = dist.map(d => +(d >= 0 && d < Math.min(3, d0)));
  for (let i = 0; i < W * H; i++) if (m.spawn[i] && dist[i] < 0) { errs.push('спавн отрезан от замка'); break; }
  let minW = 0; for (const w of [1, 2, 3]) if (starts.every(s => path(m, s.at, w))) minW = w;
  const small = routes.filter(r => !r.big), wide = routes.filter(r => r.big);
  return { m, slots, errs, routes, see, expo, share, total, def, psp, paid, budget: (funded / 48) ** .75, lens: small.map(r => r.len), wideLens: wide.map(r => r.len), dirs, area: m.road.reduce((a, b) => a + b, 0) };
}
export function iou(a, b) { // форма дороги с учётом отражений
  let best = 0; for (const fx of [0, 1]) for (const fy of [0, 1]) { let n = 0, u = 0; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const p = a[at(x, y)], q = b[at(fx ? W - 1 - x : x, fy ? H - 1 - y : y)]; n += p & q; u += p | q; } best = Math.max(best, n / u); } return best;
}
const layer = (a, cls, keep = () => true) => { let d = ''; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { if (!a[at(x, y)] || !keep(at(x, y))) continue; let e = x; while (e < W && a[at(e, y)] && keep(at(e, y))) e++; d += `M${x * C} ${y * C}h${(e - x) * C}v${C}h${-(e - x) * C}z`; x = e; } return d && `<path class="${cls}" d="${d}"/>`; };
export function svg(l, s) {
  const { m, slots, routes } = s, w = W * C, h = H * C, not = i => !m.spawn[i];
  let o = `<svg class="map" viewBox="0 0 ${w} ${h}" role="img" aria-label="Уровень ${l.n}. ${l.title}"><rect class="m-ground" width="${w}" height="${h}" rx="6"/>` + layer(m.road, 'm-road', not) + layer(s.def, 'm-def') + layer(s.psp, 'm-pspawn') + layer(m.spawn, 'm-spawn');
  for (const [x, y] of slots) o += `<circle class="m-ring" cx="${(x + 1) * C}" cy="${(y + 1) * C}" r="${RANGE * C}"/>`;
  const drawn = new Set();
  for (const r of routes) {
    const f = r.size / 2, p = r.cells.map(([x, y]) => [(x + f) * C, (y + f) * C]), key = JSON.stringify(p); if (drawn.has(key)) continue; drawn.add(key);
    const k = p.filter((c, i) => !i || i === p.length - 1 || (c[0] - p[i - 1][0]) !== (p[i + 1][0] - c[0]) || (c[1] - p[i - 1][1]) !== (p[i + 1][1] - c[1]));
    o += `<path class="m-route${r.big || r.alt ? ' m-route-big' : ''}" d="M${k.map(c => c.join(' ')).join('L')}"/>`;
    for (let i = Math.min(8, p.length >> 1); i < p.length; i += 16) { const [a, b] = p[i - 1], [c, d] = p[i]; o += `<polygon class="m-arrow" points="5,0 -3,-4 -3,4" transform="translate(${c} ${d}) rotate(${Math.round(Math.atan2(d - b, c - a) * 180 / Math.PI)})"/>`; }
  }
  const [cx, cy] = l.castle; o += `<rect class="m-castle" x="${cx * C}" y="${cy * C}" width="120" height="48" rx="3"/><text class="m-label m-label-castle" x="${cx * C + 60}" y="${cy * C + 28}" text-anchor="middle">Замок</text>`;
  slots.forEach(([x, y], i) => { o += `<rect class="m-slot" x="${x * C}" y="${y * C}" width="24" height="24" rx="2"/><text class="m-label m-label-slot" x="${(x + 1) * C}" y="${(y + 1) * C + 4}" text-anchor="middle">${label(l, i)}</text>`; });
  return o + '</svg>';
}
