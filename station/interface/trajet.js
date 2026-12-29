// Le trajet de la caméra autour de la voiture, et la place de chaque défaut dans l’image. Le film et la page utilisent le même calcul : les cadres tombent juste.
export const DUREE = 28, IPS = 30
export const DEFAUTS = [ // vraie place sur la voiture (mètres), demi-taille du cadre
  {id: 'eclat', x: -1.02, y: .925, a: .034, b: .034}, {id: 'rayure', x: -.268, y: .846, a: .105, b: .040}, {id: 'bosse', x: .615, y: .880, a: .078, b: .078},
  {id: 'fines', x: .525, y: .668, a: .112, b: .080}, {id: 'colle', x: .980, y: .730, a: .052, b: .038}]
const CLES = [ // temps, caméra, point visé, angle, décalage de l’image
  [0, [-3.95, 1.32, 3.62], [-.12, .72, 0], 37, .32], [4.6, [-3.25, 1.24, 3.98], [-.10, .74, 0], 36.5, .32],
  [7.3, [-.66, 1.03, 1.86], [-.27, .855, .89], 27, .34], [9.6, [-.50, 1.00, 1.74], [-.262, .852, .89], 25.5, .34],
  [11.5, [.20, 1.05, 1.90], [.612, .872, .89], 27, .34], [13.9, [.44, 1.02, 1.80], [.615, .874, .89], 25.5, .34],
  [16.6, [1.75, 1.22, 4.06], [.10, .75, 0], 38.5, .32], [18.9, [1.45, 1.18, 4.10], [.08, .75, 0], 38, .32],
  [21.0, [1.22, 1.00, 1.96], [.735, .722, .89], 28, .34], [23.6, [1.08, .97, 1.84], [.735, .716, .89], 27, .34],
  [25.9, [-2.10, 1.20, 4.10], [-.02, .74, 0], 38, .32], [28, [-3.95, 1.32, 3.62], [-.12, .72, 0], 37, .32]]
const val = k => [...CLES[k][1], ...CLES[k][2], Math.log(CLES[k][3]), CLES[k][4]], N = CLES.length
const pente = (k, i) => { // pentes monotones : jamais de dépassement, vitesse continue, même au bouclage
  const v = (a, b) => (val(b)[i] - val(a)[i]) / (CLES[b][0] - CLES[a][0]); let p, q; if (k == 0 || k == N - 1) { p = v(N - 2, N - 1); q = v(0, 1) } else { p = v(k - 1, k); q = v(k, k + 1) }
  return p * q <= 0 ? 0 : 2 * p * q / (p + q) }
const P = CLES.map((_, k) => Array.from({length: 8}, (_, i) => pente(k, i))), doux = x => (x = Math.min(1, Math.max(0, x)), x * x * x * (x * (6 * x - 15) + 10))
export function etat(t) {
  t = ((t % DUREE) + DUREE) % DUREE; let k = 0; while (k < N - 2 && t >= CLES[k + 1][0]) k++
  const h = CLES[k + 1][0] - CLES[k][0], s = (t - CLES[k][0]) / h, a = val(k), b = val(k + 1), s2 = s * s, s3 = s2 * s
  const v = a.map((x, i) => (2 * s3 - 3 * s2 + 1) * x + (s3 - 2 * s2 + s) * h * P[k][i] + (3 * s2 - 2 * s3) * b[i] + (s3 - s2) * h * P[k + 1][i])
  const passe = (d, f) => { const u = (t - d) / (f - d); return u <= 0 || u >= 1 ? null : {x: -3.4 + 6.8 * u, i: doux(u / .12) * doux((1 - u) / .12)} }
  const p1 = passe(.5, 4.9), p2 = passe(14.6, 18.6), p3 = passe(23.9, 27.7), p = p1 || p2 || p3
  let zuv = [-99, -98]; if (p2) zuv = [-99, p2.x]; else if (t >= 18.6 && t <= 23.9) zuv = [-99, 99]; else if (p3) zuv = [p3.x, 99]
  return {co: v.slice(0, 3), ct: v.slice(3, 6), fov: Math.exp(v[6]), dec: [v[7], 0], sx: p ? p.x : -9, si: p ? p.i : 0, zuv, t}
}
const moins = (a, b) => a.map((x, i) => x - b[i]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], croix = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = a => a.map(x => x / Math.hypot(...a))
export function projeter(e, q, ratio) { // un point de la voiture (mètres) → 0 à 1 dans l’image
  const a = unit(moins(e.ct, e.co)), b = unit(croix(a, [0, 1, 0])), h = croix(b, a), k = Math.tan(e.fov * Math.PI / 360), d = moins(q, e.co), z = dot(d, a)
  return [((dot(d, b) / z / k - e.dec[0]) / ratio + 1) / 2, (1 - (dot(d, h) / z / k - e.dec[1])) / 2, z]
}
export function cadre(e, d, ratio) { const l = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => projeter(e, [d.x + i * d.a, d.y + j * d.b, .905], ratio)), x = l.map(p => p[0]), y = l.map(p => p[1]); return [Math.min(...x), Math.min(...y), Math.max(...x), Math.max(...y)] }
