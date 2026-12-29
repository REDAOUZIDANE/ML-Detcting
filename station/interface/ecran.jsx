import {useCallback, useEffect, useRef, useState} from 'react'
import {Pellicule} from './direct.jsx'
import {ICONES} from './icones.jsx'
import {Plaque} from './loupe.jsx'
import {api, Chiffre, CL, fr, joli, jour, pct, s, Station, TYPE, useStation, Vue} from './outils.jsx'
import {Colonnes, duree} from './production.jsx'
import {Son} from './son.jsx'
import {LoupeVive} from './vive.jsx'

const depuis = (t, h) => t ? Math.max(0, Math.floor((h - new Date(t.replace(' ', 'T'))) / 1000)) : 0
const PHASE = {direct: '', ouverture: 'Ouverture de la caméra', pause: 'Photo en cours', absente: 'Caméra absente', reglage: 'Réglage automatique'}

/** Sans caméra ni photos : un autre écran, sans compte. Lisible de loin, des chiffres seulement. */
function Atelier({l, h}) {
  const p = l.passage, j = l.jour, t = p ? depuis(p.depuis, h) : 0
  return <div className="atelier-vue">{l.repete && <p className="repete" role="alert"><span>{l.repete.nombre} véhicules de suite : {TYPE[l.repete.type].toLowerCase()}. Vérifier la ligne.</span></p>}
    <div key={(p?.vehicule || '') + (p?.defauts || 0)} className={'verdict ' + (p?.defauts ? 'no' : p ? 'actif' : 'attend')} role="status">{p ? <><h1>{p.vehicule}</h1><strong>{p.defauts ? `${p.defauts} DÉFAUT${p.defauts > 1 ? 'S' : ''}` : 'RECHERCHE'}</strong></> : <strong>MONTRER LE BADGE</strong>}</div>
    <div className="chiffres"><div className={p && l.cadence_s > 0 && t > l.cadence_s ? 'retard' : ''}><span>Ce véhicule{l.cadence_s > 0 && `, prévu ${duree(l.cadence_s)}`}</span><b>{p ? duree(t) : '–'}</b></div><div><span>Véhicules aujourd’hui</span><b><Chiffre v={j.vehicules}/></b></div><div><span>Avec défaut</span><b><Chiffre v={j.avec}/><small>{j.vehicules > 0 && pct(j.avec / j.vehicules)}</small></b></div></div></div>
}

/** Le temps du véhicule, et chaque défaut à la seconde où il a été vu. */
function Frise({p, cadence, h}) {
  const t = depuis(p.depuis, h), fin = Math.max(30, cadence > 0 ? cadence * 1.15 : 0, t * 1.04), x = v => 100 * v / fin + '%'
  return <div className={'temps' + (cadence > 0 && t > cadence ? ' retard' : '')} role="img" aria-label={`${duree(t)} sur ce véhicule, ${p.defauts} défaut${s(p.defauts)}`}><div><i style={{width: x(t)}}/>{cadence > 0 && <u style={{left: x(cadence)}}/>}{p.quand.map(([a, type], k) => <b key={k} style={{left: x(a)}} title={`${TYPE[type]}, à ${duree(a)}`}/>)}</div><p><span>{duree(t)}</span>{cadence > 0 && <span>prévu {duree(cadence)}</span>}</p></div>
}

/** Une caméra. Une seule en grand : celle qui vient de voir un défaut, sinon la principale. */
function Camera({c, marche, grande}) {
  const r = c.resultat, n = r?.defauts.length || 0
  return <article data-cam={c.cle} className={'prise-vue' + (grande ? ' grande' : '') + (n ? ' touche' : '') + (c.uv ? ' uv' : '')}><Vue cam={c} large={grande ? 1920 : 480}/>
    <header><b>{c.nom}</b>{c.uv && <span className="uv">{c.type == 'simulation' ? 'UV imité' : 'Ultraviolet'}</span>}{grande && c.taille && <span>{c.taille.join(' × ')}</span>}{grande && c.ips > 0 && <span>{fr(c.ips)} images/s</span>}{c.filme && <em>REC</em>}</header>
    {marche && c.etat == 'direct' && <i className="balai"/>}{c.avance > 0 && <i className="part" style={{width: 100 * c.avance + '%'}}/>}{grande && r?.conseil && <p className="conseil" role="status">{r.conseil}</p>}</article>
}

/** Le tableau de bord : la caméra en direct, le véhicule, ses défauts et la journée. */
function Tableau({l, h}) {
  const {E} = useStation(), d = E.direct, p = l.passage, j = l.jour, cams = d.cameras, [vedette, setVedette] = useState(null), dernier = d.photos[0], vu = useRef(dernier?.id), [choc, setChoc] = useState(0), vus = d.photos.flatMap(x => x.defauts.slice(0, x.gros))
  useEffect(() => { if (dernier && dernier.id != vu.current) { setVedette({cle: dernier.cle, t: Date.now()}); setChoc(n => n + 1) } vu.current = dernier?.id }, [dernier?.id])
  const grande = cams.find(c => c.cle == vedette?.cle && h - vedette.t < 9000 && c.etat == 'direct') || cams.find(c => c.etat == 'direct') || cams[0], autres = cams.filter(c => c != grande).slice(0, 4)
  const comptes = Object.entries((p ? p.quand.map(x => x[1]) : vus.map(x => x.type)).reduce((o, t) => ({...o, [t]: [(o[t]?.[0] || 0) + 1, Math.max(0, ...vus.filter(x => x.type == t).map(x => x.ia || 0))]}), {})).sort((a, b) => b[1][0] - a[1][0]).slice(0, 4), nb = p ? p.defauts : comptes.reduce((n, x) => n + x[1][0], 0), plus = Math.max(1, ...comptes.map(x => x[1][0])), mode = nb ? 'no' : d.marche ? p ? 'actif' : 'attend' : 'arret'
  const part = j.vehicules ? j.avec / j.vehicules : 0
  return <div className="tableau">{l.repete && <p className="repete" role="alert"><span>{l.repete.nombre} véhicules de suite : {TYPE[l.repete.type].toLowerCase()}. Vérifier la ligne.</span></p>}
    <section className="haut-vue"><div className={'cams' + (autres.length ? ' plusieurs' : '')} style={{'--forme': (grande?.taille ? grande.taille[0] / grande.taille[1] : 16 / 9) * (autres.length ? 1.27 : 1)}}>{grande ? <Camera key={grande.cle} c={grande} marche={d.marche} grande/> : <div className="prise-vue grande"><p className="rien">{d.absente || 'Aucune caméra branchée. En brancher une : elle s’affiche ici toute seule.'}</p></div>}{choc > 0 && <i key={choc} className="eclair"/>}
        {autres.length > 0 && <div className="petites">{autres.map(c => <Camera key={c.cle} c={c} marche={d.marche}/>)}</div>}</div>
      <aside><div key={(d.vehicule || '') + nb + mode} className={'constat ' + mode} role="status"><p>{d.vehicule ? <Plaque v={d.vehicule}/> : <span>{d.marche ? 'Aucun badge lu' : 'Station prête'}</span>}</p>{nb > 0 ? <strong><b>{nb}</b> défaut{s(nb)}</strong> : <strong>{mode == 'actif' ? 'Recherche' : mode == 'attend' ? 'Montrer le badge' : 'À l’arrêt'}</strong>}
          {p ? <Frise p={p} cadence={l.cadence_s} h={h}/> : <small>{d.marche ? E.badge == 'tous' ? 'Les photos seront rangées sous son numéro.' : 'Le code-barres BDG du dossier véhicule suffit : ses photos seront rangées sous ce numéro.' : 'START lance la recherche des défauts.'}</small>}</div>
        {grande && <LoupeVive key={grande.cle} cam={grande} marche={d.marche}/>}
        <ul className="repartition">{comptes.map(([t, [n, ia]]) => <li key={t}><span>{TYPE[t]}</span><i><u style={{width: 100 * n / plus + '%'}}/></i><b><Chiffre v={n}/></b><small>{ia > 0 && `sûre à ${pct(ia)}`}</small></li>)}{!comptes.length && <li className="vide-l">{d.marche ? 'Chaque défaut confirmé s’ajoute ici, avec sa photo.' : 'Les défauts du véhicule arrivent ici.'}</li>}</ul></aside></section>
    <section className="bas-vue"><Pellicule/>
      <div className="indices"><div><span>Véhicules</span><b><Chiffre v={j.vehicules}/></b><small>aujourd’hui</small></div><div className={j.avec ? 'no' : ''}><span>Avec défaut</span><b><Chiffre v={j.avec}/></b><small>{j.vehicules > 0 && pct(part)}</small><i style={{'--p': part}}/></div><div><span>Aucun défaut vu</span><b><Chiffre v={j.sans}/></b><small>{j.incomplets > 0 && `${j.incomplets} pas assez regardé${s(j.incomplets)}`}</small></div><div className={l.cadence_s > 0 && j.duree > l.cadence_s ? 'av' : ''}><span>Temps moyen</span><b>{duree(j.duree) || '–'}</b><small>{l.cadence_s > 0 && `prévu ${duree(l.cadence_s)}`}</small></div></div>
      <div className="suite"><h2>Derniers véhicules</h2>{j.derniers?.length ? <ol>{j.derniers.slice(0, 5).map(x => <li key={x.id} className={x.defauts ? 'no' : x.resultat == 'INCOMPLET' ? 'av' : ''}><time>{x.debut.slice(11, 16)}</time><b>{x.vehicule}</b><span>{x.defauts ? `${x.defauts} défaut${s(x.defauts)}` : x.resultat == 'INCOMPLET' ? 'Pas assez regardé' : 'Aucun vu'}</span></li>)}</ol> : <p>Les véhicules finis arrivent ici.</p>}{j.heures?.length > 1 && <Colonnes l={j.heures.slice(-10)} nom="Véhicules par heure et par résultat"/>}</div></section></div>
}

function Plein() {
  const [oui, setOui] = useState(!!document.fullscreenElement); useEffect(() => { const f = () => setOui(!!document.fullscreenElement); addEventListener('fullscreenchange', f); return () => removeEventListener('fullscreenchange', f) }, [])
  return <button onClick={() => oui ? document.exitFullscreen() : document.documentElement.requestFullscreen()} aria-pressed={oui} title={oui ? 'Quitter le plein écran' : 'Plein écran'} aria-label="Plein écran">{ICONES.plein}</button>
}

export function GrandEcran({session, agir: envoyer, annoncer, aller}) {
  const nom = session?.nom || '', admin = session?.utilisateur?.role == 'admin', [r, setR] = useState(null), [h, setH] = useState(Date.now()), tout = useRef(), [souris, setSouris] = useState(true)
  const lire = useCallback(async () => { try { const x = await fetch('/api/ecran'); if (!x.ok) throw 0; const y = await x.text(); if (y != tout.current) { tout.current = y; setR(JSON.parse(y)) } } catch { tout.current = ''; setR({phase: 'arret'}) } }, [])
  useEffect(() => { let t, fini = false; const f = async () => { await lire(); if (!fini) t = setTimeout(f, document.hidden ? 2000 : 450) }; f(); const i = setInterval(() => setH(Date.now()), 1000); return () => { fini = true; clearTimeout(t); clearInterval(i) } }, [lire])
  useEffect(() => { let t; const f = () => { setSouris(true); clearTimeout(t); t = setTimeout(() => setSouris(false), 4000) }; f(); addEventListener('pointermove', f); return () => { clearTimeout(t); removeEventListener('pointermove', f) } }, [])
  document.title = 'Grand écran - ' + nom
  if (!r) return null
  const agir = async (u, b) => { const x = await envoyer(u, b); lire(); return x }, d = r.direct, fini = r.phase == 'resultat', liste = fini ? [...r.raisons, ...r.defauts.slice(0, 7).map((x, i) => `${i + 1}. ${TYPE[x.type]}, ${fr(x.taille_mm)} mm`)] : []
  const vivant = (r.phase == 'attente' || fini && r.ligne?.marche && h - new Date(r.fin.replace(' ', 'T')) > 25000) && (d || r.ligne?.marche), t = d?.depuis ? depuis(d.depuis, h) : 0
  const page = <div className={'ecran' + (vivant && d ? ' vif' : fini || r.numero || r.raison ? '' : ' seul') + (souris ? '' : ' immobile')}>{r.simulation && <div className="bande">SIMULATION{r.essai && ' : vidéo d’essai'}</div>}
    <header className="haut"><img className="logo" src="/static/logo.png" alt="Logo"/><b>{nom}</b>{d && <p className={'phare' + (d.marche ? ' marche' : '')}><i/>{r.travail || (d.marche ? 'Recherche en cours' : 'À l’arrêt')}{d.marche && <em>{[Math.floor(t / 3600), Math.floor(t / 60) % 60, t % 60].map(x => String(x).padStart(2, '0')).join(':')}</em>}</p>}
      <nav>{d && admin && (d.marche ? <button className="stop" onClick={() => agir('direct/stop')}>STOP</button> : <button className="start" onClick={() => agir('direct/start')}>START</button>)}{d ? <Son grand/> : <a className="b" href="/">Se connecter pour voir la caméra</a>}<Plein/></nav><span>{new Date(h).toLocaleTimeString('fr-FR', {hour: '2-digit', minute: '2-digit'})}</span></header>
    {vivant ? d ? <Tableau l={r.ligne} h={h}/> : <Atelier l={r.ligne} h={h}/> : <><div key={r.phase + (r.id || '')} className={'verdict entre ' + (fini ? CL[r.decision] : r.phase == 'erreur' ? 'av' : r.phase == 'en cours' ? 'cours' : '')} role="status">{fini ? joli(r.decision) : {attente: 'EN ATTENTE', 'en cours': 'CONTRÔLE EN COURS', erreur: 'À VÉRIFIER', arret: 'STATION ARRÊTÉE'}[r.phase]}</div>
      <main><div><h1>{r.numero}</h1><p>{r.raison || (fini && jour(r.fin) + (r.avis ? (r.avis == r.decision ? `. Confirmé par ${r.inspecteur}` : `. Corrigé par ${r.inspecteur} : ${joli(r.avis)}`) : ''))}</p><ul>{liste.map((x, i) => <li key={i}>{x}</li>)}</ul></div>
        <div id="p">{fini && r.photos > 0 && (r.mesures.eclairage == 'lampes' ? ['blanc'] : ['blanc', 'raye']).map(n => <img key={r.id + n} src={`/api/ecran/preuve_${n}.jpg?${r.id}`} alt="Défauts entourés en rouge" onError={e => e.target.remove()}/>)}</div></main></>}</div>
  return d ? <Station.Provider value={{E: {...r, ecran: r}, admin, agir, annoncer, aller, nom}}>{page}</Station.Provider> : page
}
