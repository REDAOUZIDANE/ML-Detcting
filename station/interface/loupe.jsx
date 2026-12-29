import {useEffect, useRef, useState} from 'react'
import {jour, pct, TYPE, useStation} from './outils.jsx'
export const vignettes = p => p.gros ? p.defauts.slice(0, p.gros).map((d, k) => ({p, n: k + 1, d})) : [{p, n: 0}]
export const nomVehicule = v => v && v != '-' ? v : 'Sans badge'
export const Plaque = ({v}) => <span className={'plaque' + (v && v != '-' ? '' : ' sans')}>{nomVehicule(v)}</span>

/** Une photo en grand : l'image entière, puis chaque défaut de près. Les flèches du clavier passent d'une vue à l'autre. */
export function Loupe({p, n: depart = 0, fermer, change}) {
  const {admin, agir} = useStation(), boite = useRef(), [n, setN] = useState(depart), [num, setNum] = useState(p.vehicule || ''), d = n && p.defauts[n - 1]
  useEffect(() => { boite.current.showModal() }, [])
  const touche = e => { if (/INPUT/.test(e.target.tagName)) return; if (e.key == 'ArrowRight') setN(x => Math.min(p.gros, x + 1)); if (e.key == 'ArrowLeft') setN(x => Math.max(0, x - 1)) }
  return <dialog ref={boite} className="loupe" onClose={fermer} onKeyDown={touche} onClick={e => e.target == boite.current && boite.current.close()} aria-label="Photo du défaut"><div>
    <header><Plaque v={p.vehicule}/><p>{jour(p.heure)}, {p.nom}{p.simulation ? ', simulation' : ''}</p><button onClick={() => boite.current.close()}>Fermer</button></header>
    <figure><img src={n ? `/alertes/${p.id}/${n}.jpg` : `/alertes/${p.id}.jpg`} alt={d ? `${TYPE[d.type]} vue de près` : 'Photo entière, défauts entourés en rouge'}/><figcaption>{d ? <><b>{TYPE[d.type]}</b>{d.ia ? `IA sûre à ${pct(d.ia)}` : ''}</> : <><b>Photo entière</b>{p.defauts.length ? [...new Set(p.defauts.map(x => TYPE[x.type]))].join(', ') : 'prise à la main'}</>}</figcaption></figure>
    <nav aria-label="Vues">{[0, ...Array.from({length: p.gros}, (_, k) => k + 1)].map(k => <button key={k} aria-pressed={k == n} onClick={() => setN(k)} aria-label={k ? `${TYPE[p.defauts[k - 1].type]}, de près` : 'Photo entière'}><img src={k ? `/alertes/${p.id}/${k}.jpg` : `/alertes/${p.id}.jpg`} alt=""/></button>)}</nav>
    {admin && change && <footer><form className="rang" onSubmit={async e => { e.preventDefault(); if (await agir(`defauts/${p.id}/vehicule`, {numero: num})) { change(); boite.current.close() } }}><input value={num} onChange={e => setNum(e.target.value)} placeholder="Numéro du véhicule" aria-label="Numéro du véhicule" maxLength="20" autoComplete="off"/><button disabled={num.trim().toUpperCase() == (p.vehicule || '')}>Ranger sous ce véhicule</button></form>
      <button className="danger" onClick={async () => { if (confirm('Effacer cette photo et ses gros plans ?') && await agir(`defauts/${p.id}/effacer`)) { change(); boite.current.close() } }}>Effacer la photo</button></footer>}</div></dialog>
}
