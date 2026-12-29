import {useEffect, useLayoutEffect, useRef, useState} from 'react'
import {ICONES} from './icones.jsx'
import {Loupe, vignettes} from './loupe.jsx'
import {LoupeVive} from './vive.jsx'
import {api, CadreChoix, CadreVif, calme, Champ, Choix, CL, DECISIONS, fr, joli, jour, Lien, MILIEU, Panneau, pct, s, TYPE, useStation, Vue} from './outils.jsx'
const VOYANT = {OK: ['bon', 'OK'], 'A VERIFIER': ['moyen', 'À VÉRIFIER'], 'NON OK': ['mauvais', 'NON OK'], defaut: ['mauvais', 'Défaut vu'], rien: ['bon', 'Aucun défaut vu'], place: ['', 'Pas de voiture en place'], pas_prete: ['', 'IA pas prête'], erreur: ['moyen', 'Erreur']}
const Ligne = ({n, v, c = ''}) => <li><span>{n}</span><i className={c}/><b>{v}</b></li>

function Qualite({cam, marche}) {
  const {E} = useStation(), r = cam.resultat, [c, t] = r ? VOYANT[r.etat] : ['', marche ? 'Recherche...' : 'À l’arrêt'], ok = cam.etat == 'direct', mal = r?.etat == 'rien' && r.conseil
  return <Panneau titre={E.direct.cameras.length > 1 ? cam.nom : 'Résultat'} droite={E.direct.cameras.length > 1 && cam.principale ? 'Contrôle' : ''}><p className={'etat ' + (mal ? 'moyen' : c)}>{r?.defauts.length > 0 && <strong key={r.defauts.length}>{r.defauts.length}</strong>}{r?.defauts.length > 1 ? 'défauts vus' : r?.defauts.length ? 'défaut vu' : mal ? 'Image à améliorer' : t}{!r && !marche && <small>START lance la recherche.</small>}{mal && <small>{mal}</small>}</p>
    {r?.defauts.length > 0 && <ul className="trouves">{r.defauts.slice(0, 6).map((d, i) => <li key={d.piste ?? i}><b>{TYPE[d.type]}</b>{d.taille_mm > 0 && <span>{fr(d.taille_mm)} mm</span>}<i style={{'--p': d.ia || 0}}/><em>{d.ia ? pct(d.ia) : ''}</em></li>)}</ul>}
    {(!ok || r) && <ul className="mesures">{!ok && <Ligne n="Caméra" v={{pause: 'Photo', repos: 'Repos', ouverture: 'Ouverture', reglage: 'Réglage', absente: 'Absente'}[cam.etat]} c={cam.etat == 'absente' ? 'mauvais' : 'moyen'}/>}{r?.total > 0 && <Ligne n={E.tour_s ? 'Défauts vus en tout' : 'Défauts depuis START'} v={r.total}/>}{r?.duree && <Ligne n="Temps d’analyse" v={fr(r.duree) + ' s'}/>}{ok && !cam.filme && marche && <Ligne n="Vidéo" v="Arrêtée"/>}</ul>}{r?.texte && <p className="aide petite">{r.texte.replace(/([^.])$/, '$1.')}</p>}</Panneau>
}

function Avis({r}) {
  const {agir} = useStation(), [avis, setAvis] = useState(r.avis || r.decision), [rem, setRem] = useState(r.remarque || '')
  return <div className="avis"><p className="aide">{r.avis ? `${joli(r.avis)} par ${r.inspecteur}, le ${jour(r.avis_heure)}` : "Avis de l'inspecteur"}</p><div className="rang"><Choix valeur={avis} change={setAvis} aria-label="Avis" liste={DECISIONS.map(d => [d, joli(d)])}/><button onClick={() => agir('avis', {id: r.id, avis, remarque: rem})}>Enregistrer</button></div>
    {(avis != r.decision || rem) && <input value={rem} onChange={e => setRem(e.target.value)} maxLength="300" placeholder="Pourquoi ce changement ?" aria-label="Remarque"/>}</div>
}

/** Contrôle officiel d'une voiture : photos, décision et rapport. */
function Controle() {
  const {E, admin, agir} = useStation(), [listes, setListes] = useState(null), [numero, setNumero] = useState(''), [simu, setSimu] = useState('hasard'), r = E.ecran, libre = !E.travail
  useEffect(() => { api('listes').then(setListes).catch(() => {}) }, []); useEffect(() => { if (E.direct.vehicule) setNumero(E.direct.vehicule) }, [E.direct.vehicule])
  const c = E.choix.length == 3 ? E.choix : listes ? [listes.modeles[0], listes.couleurs[0], listes.zones[0]] : null
  const changer = i => v => { const n = [...c]; n[i] = v; agir('choix', {modele: n[0], couleur: n[1], zone: n[2]}) }
  const controler = async e => { e.preventDefault(); if (await agir('controler', {numero, modele: c[0], couleur: c[1], zone: c[2], simulation: simu})) setNumero('') }
  const [ouvert, setOuvert] = useState(innerHeight > 940); useEffect(() => { if (r.phase != 'attente') setOuvert(true) }, [r.phase, r.id])
  return <details className="panneau" open={ouvert} onToggle={e => setOuvert(e.currentTarget.open)}><summary>{E.tour_s ? `Contrôle en rotation, un tour de ${fr(E.tour_s)} s` : "Contrôle d'une voiture"}{!libre && <small>{pct(E.progres || 0)}</small>}</summary><div>{admin && c && <form onSubmit={controler}><div className="trio">{['modeles', 'couleurs', 'zones'].map((k, i) => <Choix key={k} valeur={c[i]} change={changer(i)} liste={listes?.[k] || [c[i]]} aria-label={['Modèle', 'Couleur', 'Zone'][i]} disabled={!libre}/>)}</div>
    {E.simulation && <Choix valeur={simu} change={setSimu} aria-label="Voiture simulée" liste={[['hasard', 'Voiture simulée au hasard'], ['bonne', 'Voiture simulée bonne'], ['abimee', 'Voiture simulée abîmée'], ['floue', 'Photo floue'], ['mal placee', 'Voiture mal placée']]}/>}
    <div className="rang"><input value={numero} onChange={e => setNumero(e.target.value)} placeholder="Numéro de la voiture ou de la pièce" aria-label="Numéro de la voiture ou de la pièce" maxLength="20" autoComplete="off" autoCapitalize="characters"/><button className="principal" disabled={!libre}>Contrôler</button></div></form>}
    {!libre && <div className="avance"><i style={{width: (E.progres || 0) * 100 + '%'}}/></div>}
    {r.phase != 'resultat' ? <p className={'etat ' + (r.phase == 'erreur' ? 'moyen' : r.phase == 'en cours' ? 'cours' : '')}>{{attente: 'En attente', 'en cours': `Contrôle en cours : ${r.numero}`, erreur: 'À vérifier'}[r.phase]}{r.raison && <small>{r.raison}</small>}</p>
      : <div key={r.id} className="entre"><p className={'etat ' + VOYANT[r.decision][0]}>{joli(r.decision)}<small>{r.numero}{r.simulation ? ', simulation' : ''}</small></p><ul className="raisons">{r.raisons.map((x, i) => <li key={i}>{x}</li>)}</ul>
        {r.defauts.map((x, i) => <div className="defaut" key={i}><span>{i + 1}. {TYPE[x.type]}, {fr(x.taille_mm)} mm{x.ia || x.photo ? `, IA ${pct(Math.max(x.ia || 0, x.photo || 0))}` : x.ia === 0 ? ", pas confirmé par l'IA" : ''}</span>{admin && <Choix valeur={x.avis || ''} change={type => agir('avis/defaut', {id: r.id, n: i + 1, type})} aria-label={`Avis sur le défaut ${i + 1}`} liste={[...(x.avis ? [] : [['', 'Confirmer ?']]), ...Object.entries(TYPE).map(([k, t]) => [k, (k == x.type ? 'Vrai : ' : 'Plutôt : ') + t]), ['fausse', 'Fausse alarme']]}/>}</div>)}
        {admin && <Avis key={r.id + (r.avis_heure || '')} r={r}/>}<p><a className="b" href={`/rapport/${encodeURIComponent(r.numero)}?id=${r.id}`} target="_blank">Ouvrir le rapport</a></p></div>}</div></details>
}

/** La photo se détache de l'image, à l'endroit du défaut, et se range dans la pellicule. */
async function envol(b, cam, d, k) {
  const z = document.querySelector(`[data-cam="${CSS.escape(cam?.cle || '')}"] .ecran-cam>div`), i = b.querySelector('img'); if (!z || !d?.l || !cam.taille || calme() || document.hidden) return
  b.style.animation = 'none'; b.style.opacity = 0
  try {
    await i.decode(); const r = z.getBoundingClientRect(), f = b.getBoundingClientRect(), c = Math.max(160 / cam.taille[0] * r.width, 1.6 * d.l * r.width, 1.6 * d.h * r.height), px = x => x + 'px', v = i.cloneNode(); v.className = 'envol'; document.body.append(v)
    const de = {left: px(r.left + (d.x + d.l / 2) * r.width - c / 2), top: px(r.top + (d.y + d.h / 2) * r.height - c / 2), width: px(c), height: px(c)}, a = {left: px(f.left), top: px(f.top), width: px(f.width), height: px(f.height)}
    await v.animate([{...de, opacity: 0}, {...de, opacity: 1, offset: .12}, {...de, offset: .3}, a], {duration: 900, delay: 90 * k, easing: 'cubic-bezier(.45,0,.15,1)', fill: 'both'}).finished.finally(() => v.remove())
  } catch { /* photo pas encore prête : elle apparaît simplement à sa place */ } finally { b.style.opacity = '' }
}

/** Les photos du véhicule en cours : elles arrivent toutes seules, la plus récente à gauche. */
export function Pellicule() {
  const {E} = useStation(), d = E.direct, [vu, setVu] = useState(null), l = d.photos.flatMap(vignettes).slice(0, 24), rang = useRef(), connues = useRef(null)
  useLayoutEffect(() => {
    const cles = l.map(({p, n}) => p.id + '-' + n), avant = connues.current; connues.current = new Set(cles); if (!avant || !rang.current) return
    cles.map((c, i) => [c, i]).filter(([c]) => !avant.has(c)).slice(0, 6).forEach(([, i], k) => envol(rang.current.children[i], d.cameras.find(c => c.cle == l[i].p.cle), l[i].d, k))
  }, [l.map(({p, n}) => p.id + '-' + n).join()])
  return <section className="pellicule" aria-label="Photos des défauts"><h2>Photos<small>{l.length || ''}</small></h2>{l.length ? <div ref={rang}>{l.map(({p, n, d}) => <button key={p.id + '-' + n} onClick={() => setVu({p, n})}><img src={n ? `/alertes/${p.id}/${n}.jpg` : `/alertes/${p.id}.jpg`} alt=""/><span><b>{d ? TYPE[d.type] : 'Photo'}</b>{p.heure.slice(11, 16)}</span></button>)}</div>
    : <p>{d.marche ? (d.vehicule ? 'Montrer la carrosserie : chaque défaut vu est photographié tout seul, de loin et de près.' : `Montrer le ${E.badge == 'tous' ? 'badge du véhicule' : 'code-barres BDG du dossier véhicule'} à la caméra : les photos des défauts seront rangées sous son numéro.`) : 'Les photos des défauts arrivent ici pendant la recherche.'}</p>}
    {vu && <Loupe key={vu.p.id + '-' + vu.n} p={vu.p} n={vu.n} fermer={() => setVu(null)}/>}</section>
}

export function Direct() {
  const {E, admin, agir} = useStation(), d = E.direct, [cadre, setCadre] = useState(null), [zoom, setZoom] = useState(null), l = zoom && d.cameras.some(c => c.cle == zoom) ? d.cameras.filter(c => c.cle == zoom) : d.cameras, p = E.materiel.proposer, journal = useRef()
  useEffect(() => { if (journal.current) journal.current.scrollTop = 1e6 }, [E.journal])
  return <main className="direct"><section className="scene"><div className="cameras" style={{'--n': Math.ceil(Math.sqrt(l.length || 1))}}>
    {l.map(c => <article key={c.cle} data-cam={c.cle} className={'camera ' + (c.uv ? 'uv ' : '') + (c.resultat ? c.resultat.etat == 'rien' && c.resultat.conseil ? 'moyen' : VOYANT[c.resultat.etat][0] : '')}><header>{cadre == c.cle ? <><b className="consigne">Tirer un coin ou un bord, ou déplacer le cadre.</b><div className="outils"><CadreChoix cam={c} fermer={() => setCadre(null)}/></div></> : <><i className={'temoin ' + (c.etat == 'direct' ? 'on' : c.etat == 'absente' ? 'off' : '')}/><b>{c.nom}</b><span>{c.taille ? c.taille.join(' × ') : ''}{c.etat == 'direct' && c.ips > 0 && `, ${fr(c.ips)} images/s`}</span>{c.filme && <em>REC</em>}<div className="outils">{admin && !E.tour_s && <button className="lampe-uv cadrer" disabled={c.etat != 'direct'} title="Choisir la partie de l'image où chercher : le décor autour ne compte plus" onClick={() => { setCadre(c.cle); if (!c.zone) agir('cameras/' + encodeURIComponent(c.cle), {zone: MILIEU}) }}>{ICONES.cadre}Cadre</button>}{admin && c.type != 'telephone' && <button className="lampe-uv" aria-pressed={c.uv} title={c.uv ? 'Revenir à la lumière blanche' : 'La pièce est éclairée par une lampe UV'} onClick={e => { agir('cameras/' + encodeURIComponent(c.cle), {lumiere: c.uv ? null : 'uv'}) }}>{ICONES.lampe}{c.uv && c.type == 'simulation' ? 'UV imité' : 'UV'}</button>}</div></>}</header><div className="image" onClick={() => cadre == c.cle || setZoom(zoom ? null : c.cle)} title={d.cameras.length < 2 ? undefined : zoom ? 'Voir toutes les caméras' : 'Agrandir'}><Vue cam={cadre == c.cle ? {...c, zone: null} : c} large={zoom || l.length == 1 ? 1920 : 800} dessus={cadre == c.cle && <CadreVif cam={c}/>}/>{c.resultat?.conseil && <p className="conseil" role="status">{c.resultat.conseil}</p>}{d.marche && c.etat == 'direct' && <i className="cherche"/>}{c.avance > 0 && <i className="part" style={{width: 100 * c.avance + '%'}}/>}</div></article>)}
    {!l.length && <div className="vide"><p>{d.absente || "Aucune caméra trouvée. Brancher une caméra : elle s'affiche ici toute seule."}</p>{admin && <button onClick={() => agir('materiel/chercher')}>Rechercher les caméras</button>}</div>}</div><Pellicule/></section>
    <aside>{admin && p && <Panneau titre="Caméra trouvée"><p>{p.nom} est branchée.</p><button className="principal" onClick={() => agir('materiel/utiliser', {type: p.type, id: p.id})}>L'utiliser pour les contrôles</button></Panneau>}
      {d.cameras.slice(0, 1).map(c => <Qualite key={c.cle} cam={c} marche={d.marche}/>)}{l.length == 1 && <LoupeVive cam={l[0]} marche={d.marche}/>}{d.cameras.slice(1).map(c => <Qualite key={c.cle} cam={c} marche={d.marche}/>)}<Controle/><details className="panneau"><summary>Journal</summary><div className="journal" ref={journal} tabIndex="0">{E.journal.slice(-60).join('\n')}</div></details></aside></main>
}
