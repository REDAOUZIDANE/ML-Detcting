import {useState} from 'react'
import {jour, Lien, pct, s, TYPE, useStation, useSuivi} from './outils.jsx'
import {Confirmer} from './historique.jsx'
import {Loupe, nomVehicule, Plaque, vignettes} from './loupe.jsx'

/** Toutes les photos de défauts, rangées par véhicule. */
export function Defauts() {
  const {admin, agir, annoncer} = useStation(), [sur, setSur] = useState(false)
  const [v, setV] = useState(() => new URLSearchParams(location.search).get('v') || ''), [type, setType] = useState(''), [q, setQ] = useState(''), [d, relire] = useSuivi(`defauts?${new URLSearchParams({vehicule: v, type})}`, 3000), [vu, setVu] = useState(null)
  if (!d) return <p className="aide">Chargement...</p>
  const liste = d.vehicules.filter(x => !q || nomVehicule(x.vehicule).toUpperCase().includes(q.trim().toUpperCase())), total = d.vehicules.reduce((n, x) => n + x.photos, 0)
  const photos = d.photos.flatMap(p => vignettes(p).filter(x => !type || x.d?.type == type))
  return <main className="defauts"><aside className="panneau"><h2>Véhicules<small>{d.vehicules.length}</small></h2><div><input type="search" value={q} onChange={e => setQ(e.target.value)} placeholder="Chercher un numéro" aria-label="Chercher un véhicule"/>
      <div className="liste"><button aria-pressed={!v} onClick={() => setV('')}><span><b>Toutes les photos</b><small>{total} photo{s(total)}</small></span></button>{liste.map(x => <button key={x.vehicule} aria-pressed={v == x.vehicule} onClick={() => setV(x.vehicule)}><span><Plaque v={x.vehicule}/><small>{jour(x.heure)}</small></span><em>{x.defauts || x.photos}</em></button>)}</div>{!d.vehicules.length && <p className="aide">Aucun véhicule photographié pour l'instant.</p>}</div></aside>
    <section><header><h1>{v ? nomVehicule(v) : 'Défauts photographiés'}</h1><p>{photos.length} photo{s(photos.length)}{d.total > d.photos.length && ', les plus récentes'}{admin && d.vehicules.length > 0 && (v ? <button className="danger" disabled={!liste.some(x => x.vehicule == v)} onClick={() => setSur(true)}>Effacer ces photos</button> : <Lien className="b" vers="/reglages?onglet=historique">Effacer l'historique</Lien>)}</p><div className="types" role="group" aria-label="Type de défaut"><button aria-pressed={!type} onClick={() => setType('')}>Tous</button>{Object.entries(TYPE).map(([k, t]) => <button key={k} aria-pressed={type == k} onClick={() => setType(type == k ? '' : k)}>{t}</button>)}</div></header>
      {photos.length ? <div className="mur">{photos.map(({p, n, d}) => <button key={p.id + '-' + n} onClick={() => setVu({p, n})}><img src={n ? `/alertes/${p.id}/${n}.jpg` : `/alertes/${p.id}.jpg`} loading="lazy" alt=""/><span><b>{d ? TYPE[d.type] : 'Photo'}</b>{d?.ia ? pct(d.ia) : ''}<small>{v ? jour(p.heure) : nomVehicule(p.vehicule)}</small></span></button>)}</div>
        : <div className="vide"><h2>{type || v ? 'Aucune photo pour ce choix' : 'Pas encore de photo'}</h2><p>Dans Direct, cliquer sur START, montrer le badge du véhicule à la caméra, puis la carrosserie. Chaque défaut est photographié tout seul, de loin et de près.</p></div>}</section>
    {vu && <Loupe key={vu.p.id + '-' + vu.n} p={vu.p} n={vu.n} fermer={() => setVu(null)} change={relire}/>}
    {sur && <Confirmer titre="Effacer ces photos ?" bouton="Effacer pour toujours" fermer={() => setSur(false)} faire={async () => { const r = await agir('historique/effacer', {quoi: ['defauts'], vehicule: v}); if (r) { annoncer(`Effacé : ${r.texte}`, 'bon'); setV(''); await relire() } }}><p>Toutes les photos de défauts <b>{v == '-' ? 'sans badge' : `du véhicule ${v}`}</b>. Impossible de revenir en arrière.</p></Confirmer>}</main>
}
