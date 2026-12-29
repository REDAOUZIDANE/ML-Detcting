import {useEffect, useRef, useState} from 'react'
import {api, Choix, COULEUR, pct, s, TYPE, useStation, useSuivi, Vue} from './outils.jsx'
const fait = p => p.cadres.length > 0 || p.sans_defaut

/** La photo, sur laquelle on tire un cadre autour de chaque défaut. */
function Atelier({p, suivante, relire}) {
  const {agir} = useStation(), [cadres, setCadres] = useState(p.cadres), [type, setType] = useState(localStorage.typeDefaut || 'rayure'), [trait, setTrait] = useState(null), [vus, setVus] = useState(null), [charge, setCharge] = useState(false), zone = useRef()
  const point = e => { const r = zone.current.getBoundingClientRect(); return [Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (e.clientY - r.top) / r.height))] }
  const cadre = t => ({x: Math.min(t[0], t[2]), y: Math.min(t[1], t[3]), l: Math.abs(t[2] - t[0]), h: Math.abs(t[3] - t[1])})
  const choisir = t => { setType(t); localStorage.typeDefaut = t }
  const garder = async (c, sans) => { if (await agir(`photos/${p.id}/cadres`, {cadres: c, sans_defaut: sans})) { await relire(); suivante() } }
  const chercher = async () => { setCharge(true); const r = await agir(`photos/${p.id}/chercher`); setCharge(false); if (r) setVus(r) }
  const fin = () => { if (!trait) return; const c = cadre(trait); setTrait(null); if (c.l * p.largeur > 5 && c.h * p.hauteur > 5) setCadres(l => [...l, {type, ...c}]) }
  useEffect(() => { const f = e => { if (/INPUT|SELECT/.test(e.target.tagName)) return; const k = Object.keys(TYPE)[+e.key - 1]; if (k) choisir(k) }; addEventListener('keydown', f); return () => removeEventListener('keydown', f) }, [])
  const Cadre = ({c, ia, i}) => <div className={'cadre' + (ia ? ' ia' : '')} style={{left: 100 * c.x + '%', top: 100 * c.y + '%', width: 100 * c.l + '%', height: 100 * c.h + '%', borderColor: COULEUR[c.type], '--c': COULEUR[c.type]}}><span>{TYPE[c.type]}{ia && ' ' + pct(c.ia)}{!ia && i >= 0 && <button aria-label={`Effacer ce cadre : ${TYPE[c.type]}`} onPointerDown={e => e.stopPropagation()} onClick={() => setCadres(l => l.filter((_, j) => j != i))}>✕</button>}</span></div>
  return <section className="panneau"><h2>{p.nom}</h2><div><p className="aide">1. Choisir le type. 2. Tirer un cadre serré autour du défaut, avec la souris. Recommencer pour chaque défaut de la photo.</p>
    <div className="types">{Object.entries(TYPE).map(([k, t], i) => <button key={k} aria-pressed={k == type} style={{'--c': COULEUR[k]}} onClick={() => choisir(k)}><i/>{t}<kbd>{i + 1}</kbd></button>)}</div>
    <div className="atelier" ref={zone} style={{aspectRatio: `${p.largeur} / ${p.hauteur}`, maxWidth: `calc(66vh * ${p.largeur / p.hauteur})`}} onPointerDown={e => { if (e.button) return; e.currentTarget.setPointerCapture(e.pointerId); const [x, y] = point(e); setTrait([x, y, x, y]) }} onPointerMove={e => { if (trait) { const [x, y] = point(e); setTrait(t => t && [t[0], t[1], x, y]) } }} onPointerUp={fin} onPointerCancel={() => setTrait(null)}>
      <img src={`/photos-ia/${p.id}`} alt={p.nom} draggable="false"/>{cadres.map((c, i) => <Cadre key={i} c={c} i={i}/>)}{(vus || []).map((c, i) => <Cadre key={'v' + i} c={c} ia/>)}{trait && <Cadre c={{type, ...cadre(trait)}}/>}</div>
    {vus && <p className="rang"><b>{vus.length ? `L'IA voit ${vus.length} défaut${s(vus.length)} (en pointillé).` : "L'IA ne voit aucun défaut."}</b>{vus.length > 0 && <button onClick={() => { setCadres(l => [...l, ...vus.map(({ia, ...c}) => c)]); setVus(null) }}>Garder ces cadres</button>}<button onClick={() => setVus(null)}>Cacher</button></p>}
    <p className="rang"><button className="principal" disabled={!cadres.length} onClick={() => garder(cadres, false)}>Enregistrer et passer à la suivante</button><button disabled={cadres.length > 0} onClick={() => garder([], true)}>Aucun défaut sur cette photo</button><button onClick={chercher} disabled={charge}>{charge ? 'Recherche...' : "Montrer ce que l'IA voit"}</button>
      <button onClick={async () => { if (confirm('Effacer cette photo ?') && await agir(`photos/${p.id}/effacer`)) { suivante(); relire() } }}>Effacer la photo</button></p></div></section>
}

const EXAMEN = {atelier: 'Vos photos (chaque défaut jugé par une IA qui ne l’avait pas appris)', peinture: 'Petits défauts de peinture', auto: 'Voitures abîmées', metal: 'Tôles abîmées', avion: 'Avions : bosses et fissures', telephone: 'Téléphones avec rayures dessinées', sain: 'Photos ordinaires sans défaut'}

/** Photographier une pièce avec une caméra de la station, sans passer par un fichier. */
function Prise({prise}) {
  const {E, agir} = useStation(), cams = E.direct.cameras, [cle, setCle] = useState(''), [attend, setAttend] = useState(false), c = cams.find(x => x.cle == cle) || cams[0]
  if (!c) return null
  const prendre = async () => { setAttend(true); const r = await agir('photos/prendre', {camera: c.cle}); setAttend(false); if (r) prise(r.id) }
  return <section className="panneau"><h2>Photographier une pièce</h2><div><div className="apercu-cam prise"><Vue cam={c}/></div><p className="rang">{cams.length > 1 && <Choix valeur={c.cle} change={setCle} liste={cams.map(x => [x.cle, x.nom])} aria-label="Caméra"/>}<button className="principal" disabled={attend || c.etat != 'direct'} onClick={prendre}>Prendre la photo</button></p><p className="aide">Approcher la pièce : elle doit remplir l'image. Bouger un peu la pièce ou la lampe entre deux photos.</p></div></section>
}

export function Entrainement() {
  const {E, agir, annoncer} = useStation(), [d, relire] = useSuivi('photos', E.travail ? 0 : 5000), [id, setId] = useState(null), [envoi, setEnvoi] = useState(null), [vue, setVue] = useState('faire'), [survol, setSurvol] = useState(false), champ = useRef(), cours = E.travail == "Entraîner l'IA"
  useEffect(() => { relire() }, [E.travail])
  if (!d) return <p className="aide">Chargement...</p>
  const faire = d.photos.filter(p => !fait(p)), pretes = d.photos.filter(fait), avec = pretes.filter(p => p.cadres.length), p = d.photos.find(x => x.id == id) || null, liste = vue == 'faire' ? faire : pretes, m = d.modele, depart = d.depart || {}, assez = pretes.length >= d.minimum && avec.length >= d.minimum / 2
  const ajouter = async fichiers => {
    const l = [...fichiers].filter(f => f.type.startsWith('image/')); let ok = 0; const rates = []
    for (const [i, f] of l.entries()) { setEnvoi([i, l.length]); try { await api('photos?nom=' + encodeURIComponent(f.name), f, true); ok++ } catch (e) { rates.push(`${f.name} : ${e.message}`) } }
    setEnvoi(null); await relire(); setVue('faire'); annoncer(`${ok} photo${s(ok)} ajoutée${s(ok)}`, 'bon'); if (rates.length) annoncer(rates.slice(0, 3).join('\n') + (rates.length > 3 ? `\net ${rates.length - 3} autres` : ''), 'alerte')
  }
  const suivante = () => setId(i => { const l = faire.filter(x => x.id != i); return (l.find(x => x.id > i) || l[0])?.id ?? null })
  const total = Object.fromEntries(Object.keys(TYPE).map(t => [t, d.photos.reduce((n, x) => n + x.cadres.filter(c => c.type == t).length, 0)]))
  return <><div className="tuiles"><div className="tuile"><span>Photos</span><b>{d.photos.length}</b></div><div className="tuile"><span>À encadrer</span><b>{faire.length}</b></div><div className="tuile"><span>Prêtes</span><b>{pretes.length}</b><small>{d.minimum} au minimum, {d.conseille} ou plus conseillées</small></div><div className="tuile"><span>IA des photos</span><b>{m.version ? `${m.trouves}/${m.total}` : d.active ? 'De départ' : 'Aucune'}</b><small>{m.version ? 'défauts trouvés à l’essai' : !d.active || d.carte == null ? '' : d.carte ? 'sur la carte graphique' : 'sur le processeur'}</small></div></div>
    <div className="paire"><div>
      <section className={'panneau depot' + (survol ? ' sur' : '')} onDragOver={e => { e.preventDefault(); setSurvol(true) }} onDragLeave={() => setSurvol(false)} onDrop={e => { e.preventDefault(); setSurvol(false); ajouter(e.dataTransfer.files) }}><h2>Ajouter des photos</h2><div><p className="aide">Glisser les photos ici, ou les choisir. Mettre des voitures abîmées, et aussi des voitures sans défaut. Les photos restent sur ce serveur.</p>
        <input ref={champ} type="file" accept="image/*" multiple hidden onChange={e => { ajouter(e.target.files); e.target.value = '' }}/><p className="rang"><button className="principal" disabled={!!envoi} onClick={() => champ.current.click()}>{envoi ? `Envoi ${envoi[0] + 1} sur ${envoi[1]}...` : 'Choisir des photos'}</button></p>{envoi && <div className="avance"><i style={{width: 100 * envoi[0] / envoi[1] + '%'}}/></div>}</div></section>
      <Prise prise={async id => { await relire(); setVue('faire'); setId(id) }}/>
      {p && <Atelier key={p.id} p={p} suivante={suivante} relire={relire}/>}
      <section className="panneau"><h2>Photos</h2><div><div className="onglets"><button aria-pressed={vue == 'faire'} onClick={() => setVue('faire')}>À encadrer ({faire.length})</button><button aria-pressed={vue == 'pretes'} onClick={() => setVue('pretes')}>Prêtes ({pretes.length})</button></div>
        {liste.length ? <div className="vignettes">{liste.slice(0, 120).map(x => <button key={x.id} aria-pressed={x.id == id} onClick={() => { setId(x.id); document.querySelector('.contenu')?.scrollIntoView({behavior: 'smooth'}) }}><img src={`/photos-ia/${x.id}`} loading="lazy" alt=""/><span>{x.sans_defaut ? 'Sans défaut' : x.cadres.length ? `${x.cadres.length} défaut${s(x.cadres.length)}` : x.nom}</span></button>)}</div> : <p className="aide">{vue == 'faire' ? 'Aucune photo à encadrer.' : 'Aucune photo prête.'}</p>}</div></section></div>
      <div><section className="panneau"><h2>Entraîner</h2><div>{!d.pret && <p className="erreur">Outils d'entraînement absents : fermer la station, puis relancer DEMARRER.bat avec internet.</p>}
        <p className="aide">{cours ? "L'IA apprend. Les contrôles attendent la fin." : assez ? "Prêt. Pendant l'entraînement, la station ne peut pas contrôler de voiture." : `Il faut au moins ${d.minimum} photos prêtes, dont ${d.minimum / 2} avec un défaut entouré.`}</p>
        {cours && <><div className="avance"><i style={{width: 100 * (E.progres || 0) + '%'}}/></div><p className="aide" style={{marginTop: 8}}>{(E.journal.at(-1) || '').slice(10)}</p></>}
        <p className="rang">{cours ? <button onClick={() => agir('arreter')}>Arrêter</button> : <button className="principal" disabled={!d.pret || !assez || !!E.travail} onClick={() => agir('photos/entrainer')}>Entraîner l'IA</button>}</p></div></section>
        <section className="panneau"><h2>Défauts entourés</h2><div>{Object.entries(total).map(([t, n]) => <div className="hb" key={t}><span>{TYPE[t]}</span><div><i style={{width: 100 * n / Math.max(1, ...Object.values(total)) + '%'}}/></div><b>{n}</b></div>)}<p className="aide" style={{marginTop: 8}}>Pour chaque type, viser 50 défauts ou plus.</p></div></section>
        {!m.version && depart.examen && <section className="panneau"><h2>IA de départ</h2><div><p>Apprise avec {depart.vraies_photos.toLocaleString('fr-FR')} vraies photos publiques{depart.atelier ? ` et ${depart.atelier} photos de votre atelier` : ''}. À son examen, sur des photos jamais vues :</p><ul className="raisons">{Object.entries(EXAMEN).filter(([k]) => depart.examen[k]).map(([k, n]) => { const x = depart.examen[k]; return <li key={k}>{n} : {x.total ? `${x.vus} défauts trouvés sur ${x.total}, ${x.en_trop} en trop` : `${x.dont_fausse_alarme} fausse${s(x.dont_fausse_alarme)} alarme${s(x.dont_fausse_alarme)} sur ${x.images} photos`}</li> })}</ul><p className="aide">{depart.atelier ? 'Elle a vu peu de photos de votre atelier' : 'Elle ne connaît pas encore vos pièces'} : en ajouter la rend plus sûre.</p></div></section>}
        {m.version && <section className="panneau"><h2>Résultat à l'essai</h2><div><p>Sur {m.photos_essai} photos que l'IA n'a jamais vues :</p><ul><li>{m.trouves} défauts trouvés sur {m.total}</li><li>{m.bon_nom} avec le bon nom</li><li>{m.en_trop} cadre{s(m.en_trop)} en trop</li>{m.sans_defaut > 0 && <li>{m.sans_defaut_faux} fausse{s(m.sans_defaut_faux)} alarme{s(m.sans_defaut_faux)} sur {m.sans_defaut} photo{s(m.sans_defaut)} sans défaut</li>}</ul></div></section>}</div></div></>
}
