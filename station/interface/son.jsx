import {useEffect, useRef, useState} from 'react'
import {ICONES} from './icones.jsx'
import {useStation} from './outils.jsx'
// Le son d'un défaut, fabriqué par le navigateur : deux notes rondes et courtes, comme un carillon feutré. Jamais de sonnerie en rafale :
// plusieurs défauts proches donnent un seul son, et deux sons sont séparés de 2,5 secondes au moins.
export const FORCES = {discret: ['Discret', .09], normal: ['Normal', .2], fort: ['Fort', .5]}
const PAUSE = 2.5, DEFAUT = [[0, 880, .20], [.11, 659.3, .26]], NON_OK = [[0, 523.3, .30], [.16, 392, .42]]  // [départ, note, durée] : la, mi ; puis do, sol plus graves pour un véhicule NON OK
let sortie, prochain = 0, prevu = 0
const reveiller = () => { sortie ??= new AudioContext(); if (sortie.state == 'suspended') sortie.resume() }  // un navigateur reste muet jusqu'au premier clic
addEventListener('pointerdown', reveiller); addEventListener('keydown', reveiller)

/** Pose les notes à l'instant t. Attaque de 9 ms sans claquement, aigus adoucis, extinction naturelle. Rend l'instant de fin. */
export function notes(c, t, force = FORCES.normal[1], motif = DEFAUT) {
  const o = c.createGain(), doux = c.createBiquadFilter(); doux.type = 'lowpass'; doux.frequency.value = 3200; doux.Q.value = .4; o.gain.value = force; o.connect(doux).connect(c.destination); let fin = t
  for (const [d, f, l] of motif) for (const [m, v, k] of [[1, .78, 1], [2, .13, .45], [3.01, .04, .22]]) {
    const s = c.createOscillator(), g = c.createGain(), a = t + d, tenue = l * k; s.type = 'sine'; s.frequency.value = f * m
    g.gain.setValueAtTime(0, a); g.gain.setTargetAtTime(v, a, .0028); g.gain.setTargetAtTime(0, a + .016, tenue * .55); s.connect(g).connect(o); s.start(a); s.stop(a + tenue * 5); fin = Math.max(fin, a + tenue * 5)
  }
  return fin
}
/** Renvoie faux si le navigateur bloque encore le son. */
function sonner(force, motif, tout_de_suite) {
  reveiller(); if (sortie.state != 'running') return false
  const t = sortie.currentTime; if (tout_de_suite || t >= prochain) { notes(sortie, t + .02, FORCES[force][1], motif); prochain = t + PAUSE } else if (prevu < t) { prevu = prochain; notes(sortie, prochain, FORCES[force][1], motif); prochain += PAUSE }
  return true
}
const lire = () => { const v = localStorage.getItem('son'); return v == 'non' ? 'muet' : FORCES[v] ? v : 'discret' }

/** Le bouton du son. Il sonne quand un défaut est confirmé en direct, ou quand un contrôle finit NON OK. Le choix reste sur cet ordinateur. */
export function Son({grand}) {
  const {E} = useStation(), [force, setForce] = useState(lire), [ouvert, setOuvert] = useState(false), [bloque, setBloque] = useState(false), compte = useRef({}), boite = useRef(), {depart, alarmes: a = 0} = E.direct, r = E.ecran, c = r.phase == 'resultat' && r.defauts.length ? r.id : 0, controle = useRef(c), oui = force != 'muet'
  const jouer = motif => { if (oui) setBloque(!sonner(force, motif)) }
  const entendre = (depart, n) => { const c = compte.current; if (c.depart != depart) compte.current = {depart, n}; else if (n > c.n) { jouer(DEFAUT); c.n = n } }  // la réponse la plus rapide sonne, les suivantes ne répètent pas
  useEffect(() => entendre(depart, a), [depart, a]); useEffect(() => { const f = e => entendre(...e.detail); addEventListener('alarmes', f); return () => removeEventListener('alarmes', f) })
  useEffect(() => { if (!grand || !oui) return; sortie ??= new AudioContext(); const f = () => setBloque(sortie.state != 'running'), t = setTimeout(f, 700); sortie.addEventListener('statechange', f); return () => { clearTimeout(t); sortie.removeEventListener('statechange', f) } }, [])  // sur le grand écran, personne ne clique : le dire tout de suite
  useEffect(() => { if (c && c != controle.current) jouer(r.decision == 'NON OK' ? NON_OK : DEFAUT); controle.current = c }, [c])
  useEffect(() => { if (!bloque) return; const f = () => setBloque(false); addEventListener('click', f); return () => removeEventListener('click', f) }, [bloque])  // n'importe quel clic débloque le son
  useEffect(() => { if (!ouvert) return; const f = e => { if (e.key == 'Escape' || e.type == 'pointerdown' && !boite.current.contains(e.target)) setOuvert(false) }; addEventListener('pointerdown', f); addEventListener('keydown', f); return () => { removeEventListener('pointerdown', f); removeEventListener('keydown', f) } }, [ouvert])
  const choisir = v => { setForce(v); setBloque(false); localStorage.setItem('son', v == 'muet' ? 'non' : v); if (v != 'muet') { reveiller(); sortie.resume().then(() => sonner(v, DEFAUT, true)) } }
  return <div className="boite-son" ref={boite}>
    <button className={'son' + (bloque ? ' bloque' : '')} aria-haspopup="true" aria-expanded={ouvert} onClick={e => { e.stopPropagation(); if (bloque) { setBloque(false); sortie?.resume().then(() => sonner(force, DEFAUT, true)) } else setOuvert(!ouvert) }} title={bloque ? 'Le navigateur bloque le son : cliquer pour l’activer' : 'Son des défauts'} aria-label={bloque ? 'Activer le son' : 'Son des défauts'}>{oui && !bloque ? ICONES.son : ICONES.muet}{grand && bloque && <span>Activer le son</span>}</button>
    {ouvert && <div className="menu-son" role="group" aria-label="Son des défauts"><b>Son des défauts</b><div className="segment">{[['muet', 'Muet'], ...Object.entries(FORCES).map(([k, x]) => [k, x[0]])].map(([k, x]) => <button key={k} aria-pressed={force == k} onClick={() => choisir(k)}>{x}</button>)}</div><small>Un seul son, même pour plusieurs défauts proches.</small></div>}
  </div>
}
