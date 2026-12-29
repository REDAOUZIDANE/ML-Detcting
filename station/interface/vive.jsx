import {useEffect, useRef, useState} from 'react'
import {calme, ecoutes, fr, pct, TYPE} from './outils.jsx'
const L = 672, H = 380, ARRET = 2600  // points de la loupe, et temps passé sur chaque défaut
/** Largeur montrée autour d'un défaut, en pixels de la caméra : le même calcul que loupe() dans direct.py. */
const fenetre = (d, l, forme) => Math.min(l, l * forme * L / H, Math.max(72, 2.4 * d[7] * l, 2.4 * d[8] * l * forme * L / H))

/** La loupe : elle va d'un défaut à l'autre et le montre de près, en direct. Arrivée dessus, elle demande les vrais pixels de la caméra. Sans défaut, elle parcourt l'image. */
export function LoupeVive({cam, marche}) {
  const toile = useRef(), [vise, setVise] = useState(null)
  useEffect(() => {
    let img = null, l = [], n = null, depuis = 0, v = null, t, net = null, fini = false; const plein = cam.taille?.[0], c = toile.current.getContext('2d'); c.imageSmoothingQuality = 'high'
    ecoutes.set(cam.cle, (i, d) => { img = i; l = d.filter(x => x[4]) })
    const finesse = async () => {  // l'image du défaut à la pleine finesse de la caméra, et pas celle, réduite, de la page
      while (!fini) {
        const p = n; let i = null, u
        if (p !== null && !document.hidden) try { const r = await fetch(`/api/direct/${encodeURIComponent(cam.cle)}/loupe.jpg?piste=${p}`); if (r.status == 200) { u = URL.createObjectURL(await r.blob()); i = new Image(); i.src = u; await i.decode() } } catch { i = null }
        if (p === n) net = i && [p, i]
        if (u) URL.revokeObjectURL(u)
        await new Promise(r => setTimeout(r, p === null ? 120 : 90))
      }
    }
    const f = () => {
      t = requestAnimationFrame(f); if (!img?.naturalWidth) return
      const W = img.naturalWidth, G = img.naturalHeight, m = performance.now(); let k = l.findIndex(x => x[0] == n)
      if (l.length && (k < 0 || m - depuis > ARRET)) { k = (k + 1) % l.length; if (l[k][0] != n) { n = l[k][0]; const [, type, ia, mm] = l[k]; net = null; setVise([type, ia, mm, plein && L / fenetre(l[k], plein, G / W)]) } depuis = m } else if (!l.length && n !== null) { n = null; setVise(null) }
      const d = l[k], u = m / 1000, a = d ? [(d[5] + d[7] / 2) * W, (d[6] + d[8] / 2) * G, fenetre(d, plein || W, G / W) * W / (plein || W)] : [W * (.5 + (marche && !calme() ? .3 * Math.sin(u * .55) : 0)), G * (.5 + (marche && !calme() ? .26 * Math.sin(u * .23) : 0)), W / 2.6]
      v = v && !calme() ? v.map((x, j) => x + (a[j] - x) * .13) : a
      const w = v[2], h = w * H / L, x = Math.min(Math.max(v[0] - w / 2, 0), W - w), y = Math.min(Math.max(v[1] - h / 2, 0), Math.max(0, G - h)); c.fillStyle = '#050607'; c.fillRect(0, 0, L, H)
      if (net && net[0] === n && Math.abs(w / a[2] - 1) < .03 && Math.hypot(v[0] - a[0], v[1] - a[1]) < .03 * w) c.drawImage(net[1], 0, 0, L, H); else c.drawImage(img, x, y, w, h, 0, 0, L, H)
    }
    f(); finesse(); return () => { fini = true; cancelAnimationFrame(t); ecoutes.delete(cam.cle) }
  }, [cam.cle, marche, cam.etat == 'direct', cam.taille?.[0]])
  if (cam.etat != 'direct') return <canvas ref={toile} hidden/>
  return <figure className={'vive' + (vise ? ' vise' : '') + (cam.uv ? ' uv' : '')}><canvas ref={toile} width={L} height={H} role="img" aria-label="Vue de près"/><i/><figcaption>{vise ? <><b>{TYPE[vise[0]]}{vise[2] > 0 && ` ${fr(vise[2])} mm`}</b>{pct(vise[1])}{vise[3] >= 1.5 && <small>agrandi {fr(Math.round(vise[3]))} fois</small>}</> : marche ? 'Recherche de près' : 'Vue de près'}</figcaption></figure>
}
