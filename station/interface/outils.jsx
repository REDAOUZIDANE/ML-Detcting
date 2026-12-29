import {createContext, useCallback, useContext, useEffect, useRef, useState} from 'react'
export const CL = {OK: 'ok', 'A VERIFIER': 'av', 'NON OK': 'no'}, DECISIONS = Object.keys(CL)
export const TYPE = {bosse: 'Bosse', rayure: 'Rayure', eclat: 'Éclat', fissure: 'Fissure', coulure: 'Coulure', tache: 'Tache'}
export const joli = d => (d || '').replace('A VERIFIER', 'À VÉRIFIER'), fr = x => String(x ?? '').replace('.', ','), pct = x => Math.round(100 * x) + ' %'
export const jour = d => d ? `${d.slice(8, 10)}/${d.slice(5, 7)}/${d.slice(0, 4)} ${d.slice(11, 16)}` : ''
export const s = n => n > 1 ? 's' : ''

export async function api(u, b, brut) {
  let r
  try { r = await fetch('/api/' + u, b === undefined ? {} : {method: 'POST', headers: {'X-Station': '1', ...(brut ? {} : {'Content-Type': 'application/json'})}, body: brut ? b : JSON.stringify(b)}) }
  catch { throw Error('La station ne répond plus') }
  if (r.status == 401) { window.dispatchEvent(new Event('session')); throw Error('Session finie') }
  const j = await r.json().catch(() => ({}))
  if (!r.ok) throw Error(typeof j.detail == 'string' ? j.detail : 'Valeur incorrecte')
  return j
}

export const Station = createContext(null), useStation = () => useContext(Station)

/** Relit une adresse régulièrement ; ne redessine que si la réponse a changé. */
export function useSuivi(u, ms, actif = true) {
  const [v, setV] = useState(null), [err, setErr] = useState(''), vu = useRef('')
  const lire = useCallback(async () => {
    try { const x = await api(u), k = JSON.stringify(x); if (k != vu.current) { vu.current = k; setV(x) } setErr('') }
    catch (e) { setErr(e.message) }
  }, [u])
  useEffect(() => {
    if (!actif) return
    let fini = false, t
    const tour = async () => { await lire(); if (!fini && ms) t = setTimeout(tour, ms) }
    tour(); return () => { fini = true; clearTimeout(t) }
  }, [lire, ms, actif])
  return [v, lire, err]
}

export const Mot = ({d}) => d ? <span className={'mot ' + CL[d]}>{joli(d)}</span> : null
export const Champ = ({nom, children, large}) => <div className={large ? 'large' : ''}><label>{nom}{children}</label></div>
export const Choix = ({valeur, liste, change, ...p}) => <select value={valeur} onChange={e => change(e.target.value)} {...p}>{liste.map(x => Array.isArray(x) ? <option key={x[0]} value={x[0]}>{x[1]}</option> : <option key={x}>{x}</option>)}</select>
export const Lien = ({vers, children, ...p}) => { const {aller} = useStation(); return <a href={vers} onClick={e => { if (!e.ctrlKey && !e.metaKey) { e.preventDefault(); aller(vers) } }} {...p}>{children}</a> }
export const Etat = ({c, t, d, children}) => <li className={'puce ' + c}><i/><span><b>{t}</b><small>{d}</small></span>{children}</li>

/** Caméra affichée partout : couleur et texte. */
export function camera(E) {
  if (E.simulation) return ['essai', 'Caméra simulée']
  if (E.camera.type == 'telephone') return [{prete: 'on', absente: 'off'}[E.camera.etat] || '', 'Téléphone']
  if (!E.materiel.pret) return ['', 'Recherche...']
  return E.materiel.nom ? ['on', E.materiel.nom] : ['off', 'Caméra absente']
}

export const Panneau = ({titre, droite, children, ...p}) => <section className="panneau" {...p}><h2>{titre}{droite != null && droite !== '' && <small>{droite}</small>}</h2><div>{children}</div></section>
export const COULEUR = {bosse: '#4da3ff', rayure: '#ff4d5e', eclat: '#ff9d2e', fissure: '#c78bff', coulure: '#2fd3c4', tache: '#e8d34a'}

export const calme = () => matchMedia('(prefers-reduced-motion: reduce)').matches

/** Un nombre qui défile jusqu'à sa nouvelle valeur. */
export function Chiffre({v, format = String}) {
  const [n, setN] = useState(calme() ? v : 0), vu = useRef(n)
  useEffect(() => {
    const de = vu.current; if (calme() || document.hidden || de == v) { vu.current = v; setN(v); return }
    let i; const t0 = performance.now(), f = t => { const k = Math.min(1, (t - t0) / 650), x = Math.round(de + (v - de) * (1 - (1 - k) ** 3)); vu.current = x; setN(x); if (k < 1) i = requestAnimationFrame(f) }
    i = requestAnimationFrame(f); return () => cancelAnimationFrame(i)
  }, [v])
  return format(n)
}

/** Les carrés rouges : deux coins dès que l'IA voit un défaut, le carré entier avec son nom quand elle le revoit et le photographie.
Un nom se met où il ne cache rien : au-dessus, dessous, à droite ou à gauche. Sans place, il ne s'affiche pas ; la liste à côté les donne tous. */
function Carres({l, boite}) {
  const cotes = useRef(new Map()), W = boite.current?.clientWidth || 1, H = boite.current?.clientHeight || 1, court = W < 560, B = 9
  const pris = l.map(([n, , , , , x, y, w, h]) => ({n, g: x * W - B, t: y * H - B, d: (x + w) * W + B, b: (y + h) * H + B})), noms = new Map()
  for (const [n, type, ia, mm, sur] of [...l].sort((a, b) => b[2] - a[2])) {
    if (!sur) continue
    const c = pris.find(r => r.n == n), texte = TYPE[type] + (mm > 0 ? ` ${fr(mm)} mm` : ia > 0 && !court ? ' ' + pct(ia) : ''), lt = texte.length * 8.6 + 18, ht = 26
    const places = [{g: c.g, t: c.t - ht}, {g: c.g, t: c.b}, {g: c.d - lt, t: c.t - ht}, {g: c.d - lt, t: c.b}, {g: c.d, t: c.t}, {g: c.g - lt, t: c.t}].map((p, k) => ({...p, k, d: p.g + lt, b: p.t + ht})), avant = cotes.current.get(n)
    const libre = p => p.g >= -2 && p.t >= 0 && p.d <= W + 2 && p.b <= H + 2 && !pris.some(r => r.n != n && p.g < r.d - 1 && r.g < p.d - 1 && p.t < r.b - 1 && r.t < p.b - 1)
    const p = [places[avant], ...places].find(p => p && libre(p)); if (!p) continue
    cotes.current.set(n, p.k); pris.push({...p, n: 'nom' + n}); noms.set(n, {texte, left: p.g - c.g + 'px', top: p.t - c.t + 'px'})
  }
  return l.map(([n, , , , sur, x, y, w, h]) => <b key={n} className={'piste' + (sur ? ' pris' : '')} style={{left: x * W - B, top: y * H - B, width: w * W + 2 * B, height: h * H + 2 * B}}>{noms.has(n) && <span style={{left: noms.get(n).left, top: noms.get(n).top}}>{noms.get(n).texte}</span>}</b>)
}

export const ecoutes = new Map()  // caméra -> ce que la loupe fait de chaque image reçue

/** Le cadre de recherche : la station regarde seulement dedans. MILIEU : le même que dans direct.py. */
export const MILIEU = [.14, .1, .86, .96], TOUT = [0, 0, 1, 1]
export const Cadre = ({z, children}) => <i className="cadrage" style={{left: 100 * z[0] + '%', top: 100 * z[1] + '%', width: 100 * (z[2] - z[0]) + '%', height: 100 * (z[3] - z[1]) + '%'}}>{children && <span>{children}</span>}</i>

const POIGNEES = {gh: 'coin en haut à gauche', h: 'bord du haut', dh: 'coin en haut à droite', d: 'bord droit', db: 'coin en bas à droite', b: 'bord du bas', gb: 'coin en bas à gauche', g: 'bord gauche'}
/** Le cadre se change sur l'image : tirer un coin ou un bord, ou déplacer le tout, avec la souris, le doigt ou les flèches du clavier. Il compte dès qu'on le lâche. */
export function CadreVif({cam}) {
  const {agir} = useStation(), [z, setZ] = useState(cam.zone || TOUT), vu = useRef(z), pris = useRef(null), boite = useRef(), mettre = v => { vu.current = v; setZ(v) }, garder = () => agir('cameras/' + encodeURIComponent(cam.cle), {zone: vu.current.map(x => Math.round(x * 1000) / 1000)})
  useEffect(() => { if (!pris.current) mettre(cam.zone || TOUT) }, [cam.zone?.join()])
  const entre = (v, a, b) => Math.min(b, Math.max(a, v)), MINI = .12
  const tirer = (k, x, y, [g, h, d, b]) => k ? [k.includes('g') ? entre(g + x, 0, d - MINI) : g, k.includes('h') ? entre(h + y, 0, b - MINI) : h, k.includes('d') ? entre(d + x, g + MINI, 1) : d, k.includes('b') ? entre(b + y, h + MINI, 1) : b]
    : [g + (x = entre(x, -g, 1 - d)), h + (y = entre(y, -h, 1 - b)), d + x, b + y]
  const gestes = k => ({onPointerDown: e => { if (e.button) return; e.preventDefault(); e.stopPropagation(); e.currentTarget.setPointerCapture(e.pointerId); e.currentTarget.focus({preventScroll: true}); const r = boite.current.getBoundingClientRect(); pris.current = {k, x: e.clientX, y: e.clientY, l: r.width, h: r.height, z: vu.current} },
    onPointerMove: e => { const p = pris.current; if (p) mettre(tirer(p.k, (e.clientX - p.x) / p.l, (e.clientY - p.y) / p.h, p.z)) },
    onLostPointerCapture: () => { const p = pris.current; pris.current = null; if (p && p.z.join() != vu.current.join()) garder() },
    onKeyDown: e => { const p = e.shiftKey ? .05 : .01, f = {ArrowLeft: [-p, 0], ArrowRight: [p, 0], ArrowUp: [0, -p], ArrowDown: [0, p]}[e.key]; if (f) { e.preventDefault(); e.stopPropagation(); mettre(tirer(k, ...f, vu.current)); garder() } }})
  return <div ref={boite} className="cadre-vif" onClick={e => e.stopPropagation()}><div className="cadrage" tabIndex="0" role="group" aria-label="Cadre de recherche : le déplacer" style={{left: 100 * z[0] + '%', top: 100 * z[1] + '%', width: 100 * (z[2] - z[0]) + '%', height: 100 * (z[3] - z[1]) + '%'}} {...gestes('')}>
    {Object.entries(POIGNEES).map(([k, nom]) => <b key={k} className={'poignee po-' + k} tabIndex="0" role="button" aria-label={'Tirer le ' + nom} {...gestes(k)}/>)}</div></div>
}
/** Les deux raccourcis du cadre, à côté de l'image. */
export const CadreChoix = ({cam, fermer}) => { const {agir} = useStation(), zone = z => () => agir('cameras/' + encodeURIComponent(cam.cle), {zone: z}); return <><button aria-pressed={!cam.zone} onClick={zone(TOUT)}>Toute l'image</button><button aria-pressed={cam.zone?.join() == MILIEU.join()} onClick={zone(MILIEU)}>Au milieu</button><button className="principal" onClick={fermer}>Terminé</button></> }

/** Image d'une caméra en direct. Les carrés arrivent avec l'image, jamais après : ils suivent une pièce qui bouge. */
export function Vue({cam, large = 960, dessus}) {
  const img = useRef(), boite = useRef(), [forme, setForme] = useState(cam.taille ? cam.taille[0] / cam.taille[1] : 16 / 9), [vide, setVide] = useState(true), [carres, setCarres] = useState([])
  useEffect(() => {
    let fini = false, t, url
    const f = async () => {
      let attente = 90
      try {
        const r = await fetch(`/api/direct/${encodeURIComponent(cam.cle)}.jpg?l=${large}&nu=1`); if (r.status == 401) return window.dispatchEvent(new Event('session'))
        const a = r.headers.get('X-Alarmes'); if (a) dispatchEvent(new CustomEvent('alarmes', {detail: a.split(' ').map(Number)}))  // le son part avec l'image du défaut
        if (r.status != 200) { setVide(true); setCarres([]); attente = 600 }
        else { const d = JSON.parse(r.headers.get('X-Defauts') || '[]'), u = URL.createObjectURL(await r.blob()); if (fini || !img.current) return URL.revokeObjectURL(u); img.current.src = u; await img.current.decode().catch(() => {}); if (url) URL.revokeObjectURL(url); url = u; setCarres(v => v.length || d.length ? d : v); ecoutes.get(cam.cle)?.(img.current, d); if (img.current?.naturalWidth) { setForme(img.current.naturalWidth / img.current.naturalHeight); setVide(false) } }
      } catch { attente = 1500 }
      if (!fini) t = setTimeout(f, document.hidden ? 1000 : attente)
    }
    f(); return () => { fini = true; clearTimeout(t); if (url) URL.revokeObjectURL(url) }
  }, [cam.cle, large])
  return <div className="ecran-cam"><div ref={boite} style={{aspectRatio: forme, width: `min(100cqw, 100cqh * ${forme})`}}><img ref={img} alt={cam.nom} style={{visibility: vide ? 'hidden' : 'visible'}}/>{!vide && cam.zone && <Cadre z={cam.zone}>{large > 900 && cam.resultat?.etat == 'rien' && !cam.resultat.conseil && 'Placer la pièce dans le cadre'}</Cadre>}{!vide && <Carres l={carres} boite={boite}/>}{!vide && dessus}</div>
    {vide && <p>{cam.message || {pause: 'Photo en cours', reglage: 'Réglage automatique', repos: 'Caméra au repos', absente: 'Caméra absente'}[cam.etat] || 'Ouverture de la caméra...'}</p>}</div>
}
