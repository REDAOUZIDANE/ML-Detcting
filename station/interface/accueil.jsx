import {useEffect, useRef} from 'react'
import {cadre, DEFAUTS, DUREE, etat, IPS} from './trajet.js'
// L'accueil : une Fiat Grizzly dans un tunnel de contrôle, en images de synthèse. Le film fait le tour, zoome, passe en ultraviolet.
// Les cadres rouges sont posés par la page, au bon endroit à chaque image : ils restent nets sur tous les écrans.
const RATIO = 16 / 9, NOMS = {eclat: ['Éclat', '10 mm'], rayure: ['Rayure', '180 mm'], bosse: ['Bosse', '110 mm'], fines: ['Micro-rayures', '0,5 mm'], colle: ['Trace de colle', '65 mm']}
const BLANC = {eclat: 1, rayure: 1, bosse: 1}, passage = (x, debut, duree) => debut + duree * (x + 3.4) / 6.8  // le moment où la lumière arrive sur le défaut
const VU = Object.fromEntries(DEFAUTS.map(d => [d.id, BLANC[d.id] ? passage(d.x, .5, 4.4) + .12 : passage(d.x, 14.6, 4) + .25])), FIN = 27.1
const doux = x => (x = Math.min(1, Math.max(0, x)), x * x * (3 - 2 * x)), large = etat(0), echelle = e => 1 / (Math.hypot(...e.co.map((x, i) => x - e.ct[i])) * Math.tan(e.fov * Math.PI / 360)), UN = echelle(large)

export function Accueil() {
  const film = useRef(), scene = useRef(), cadres = useRef({}), mode = useRef(), zoom = useRef(), compte = useRef()
  useEffect(() => {
    const v = film.current, s = scene.current, calme = matchMedia('(prefers-reduced-motion: reduce)'); let L = 1, H = 1, arret = false, id = 0, dernier = -1
    const taille = new ResizeObserver(() => { L = s.clientWidth; H = s.clientHeight; dernier = -1; dessiner(calme.matches ? 3.6 : v.currentTime) }); taille.observe(s)
    function dessiner(t) {
      t = Math.round(t * IPS) / IPS; if (t == dernier) return; dernier = t
      const e = etat(t), l = Math.max(L, H * RATIO), h = l / RATIO, [px, py] = getComputedStyle(v).objectPosition.split(' ').map(x => parseFloat(x) / 100), ox = (L - l) * px, oy = (H - h) * py; let n = 0
      for (const d of DEFAUTS) {
        const b = cadres.current[d.id], a = t >= VU[d.id] ? doux((t - VU[d.id]) / .35) * (1 - doux((t - FIN) / .6)) : 0; b.style.opacity = a; if (!a) continue; n++
        let [x0, y0, x1, y1] = cadre(e, d, RATIO).map((c, i) => i % 2 ? oy + c * h : ox + c * l); const large = x1 - x0, bord = Math.max(5, Math.min(12, large * .08)), g = 1 + .7 * (1 - doux((t - VU[d.id]) / .35)), mini = 22  // un défaut minuscule garde un cadre visible
        const w = Math.max(mini, large + 2 * bord) * g, k = Math.max(mini, y1 - y0 + 2 * bord) * g, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2
        b.style.width = w + 'px'; b.style.height = k + 'px'; b.style.transform = `translate(${cx - w / 2}px,${cy - k / 2}px)`; b.className = 'cible' + (large > 110 ? ' nommee' : '') + (cy - k / 2 < 44 || d.id == 'fines' ? ' dessous' : '')
      }
      const uv = e.zuv[1] > e.zuv[0] + 1 && t > 14.6 && t < 27.2 && e.zuv[0] < -.5 && e.zuv[1] > -.5; mode.current.textContent = uv ? 'Ultraviolet 365 nm' : 'Lumière blanche'; mode.current.className = uv ? 'ultra' : ''
      zoom.current.textContent = `Zoom ×${(echelle(e) / UN).toFixed(1).replace('.', ',')}`; compte.current.textContent = n ? `${n} défaut${n > 1 ? 's' : ''}` : 'Recherche'
    }
    const suivre = (_, m) => { if (arret) return; dessiner(m?.mediaTime ?? v.currentTime); id = v.requestVideoFrameCallback ? v.requestVideoFrameCallback(suivre) : requestAnimationFrame(suivre) }
    const lancer = () => { if (calme.matches) { v.pause(); dessiner(3.6) } else v.play().catch(() => 0) }, toucher = () => { if (v.paused) lancer() }
    suivre(); lancer(); calme.addEventListener('change', lancer); addEventListener('pointerdown', toucher)
    return () => { arret = true; v.cancelVideoFrameCallback?.(id); cancelAnimationFrame(id); taille.disconnect(); calme.removeEventListener('change', lancer); removeEventListener('pointerdown', toucher) }
  }, [])
  return <div className="film" ref={scene} aria-hidden="true"><video ref={film} poster="/static/accueil.jpg" autoPlay muted loop playsInline disablePictureInPicture preload="auto"><source src="/static/accueil.webm" type="video/webm"/><source src="/static/accueil.mp4" type="video/mp4"/></video>
    {DEFAUTS.map(d => <div key={d.id} ref={e => { cadres.current[d.id] = e }} className="cible" style={{opacity: 0}}><b>{NOMS[d.id][0]}<i>{NOMS[d.id][1]}</i></b></div>)}
    <p className="releve"><span ref={mode}>Lumière blanche</span><span ref={zoom}>Zoom ×1,0</span><span ref={compte}>Recherche</span></p><small>Fiat Grizzly, image de synthèse</small></div>
}
