// Interface de la station, en React. Compilée dans static/app.js : le serveur n'a besoin ni de Node ni d'internet.
import {useCallback, useEffect, useLayoutEffect, useRef, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {api, Lien, Station, TYPE, useStation, useSuivi} from './outils.jsx'
import {Direct} from './direct.jsx'
import {Defauts} from './defauts.jsx'
import {duree, Production} from './production.jsx'
import {ICONES} from './icones.jsx'
import {Plaque} from './loupe.jsx'
import {Accueil} from './accueil.jsx'
import {Son} from './son.jsx'
import {Enregistrements} from './enregistrements.jsx'
import {Reglages} from './reglages.jsx'
import {Rapports} from './rapports.jsx'
import {Utilisateurs} from './utilisateurs.jsx'
import {GrandEcran} from './ecran.jsx'

document.documentElement.dataset.theme = localStorage.getItem('theme') || 'jour'
const PAGES = {direct: ['Direct', Direct], defauts: ['Défauts', Defauts], production: ['Production', Production], enregistrements: ['Vidéos', Enregistrements], reglages: ['Réglages', Reglages], rapports: ['Rapports', Rapports], utilisateurs: ['Utilisateurs', Utilisateurs, 1]}

function Connexion({session, entree}) {
  const [nom, setNom] = useState(''), [mdp, setMdp] = useState(''), [err, setErr] = useState(''), [attend, setAttend] = useState(false), [clair, setClair] = useState(false), premier = session.premier
  const envoyer = async e => { e.preventDefault(); setErr(''); setAttend(true); try { await api(premier ? 'premier' : 'connexion', {nom, motdepasse: mdp}); await entree() } catch (x) { setErr(x.message) } setAttend(false) }
  return <main className="entree"><Accueil/><form onSubmit={envoyer}><div><img className="logo" src="/static/logo.png" alt="Logo"/><h1>{session.nom}</h1><p className="metier">Contrôle des défauts de carrosserie</p>
    <p className="aide">{premier ? 'Premier démarrage : créer le compte admin. Mot de passe de 8 caractères au minimum.' : 'Entrer son email et son mot de passe.'}</p>
    <label>Email ou nom<input value={nom} onChange={e => setNom(e.target.value)} autoComplete="username" autoFocus required/></label><label>Mot de passe<span className="secret"><input type={clair ? 'text' : 'password'} spellCheck="false" autoCapitalize="off" value={mdp} onChange={e => setMdp(e.target.value)} autoComplete={premier ? 'new-password' : 'current-password'} required/><button type="button" aria-pressed={clair} onClick={() => setClair(!clair)}>{clair ? 'Cacher' : 'Afficher'}</button></span></label>
    <p className="erreur" role="alert">{err}</p><button className="principal" disabled={attend}>{premier ? 'Créer le compte admin' : 'Entrer'}</button></div></form></main>
}

/** Le temps passé sur ce véhicule, et le temps prévu. En retard : il passe à l'orange. */
export function Chrono({p, cadence}) {
  const [t, setT] = useState(0); useEffect(() => { const f = () => setT(Math.max(0, Math.floor((Date.now() - new Date(p.depuis.replace(' ', 'T'))) / 1000))); f(); const i = setInterval(f, 1000); return () => clearInterval(i) }, [p.depuis])
  return <em className={'chrono' + (cadence > 0 && t > cadence ? ' retard' : '')}>{duree(t)}{cadence > 0 && ` sur ${duree(cadence)}`}</em>
}

/** START, STOP, le véhicule en cours et la photo : toujours sous la main, sur toutes les pages. */
function Commandes() {
  const {E, admin, agir} = useStation(), d = E.direct, [num, setNum] = useState(''), [t, setT] = useState(0), eclair = useRef()
  useEffect(() => { const f = () => setT(d.depuis ? Math.max(0, Math.floor((Date.now() - new Date(d.depuis.replace(' ', 'T'))) / 1000)) : 0); f(); const i = setInterval(f, 1000); return () => clearInterval(i) }, [d.depuis])
  const duree = [Math.floor(t / 3600), Math.floor(t / 60) % 60, t % 60].map(x => String(x).padStart(2, '0')).join(':')
  return <footer className={'bas' + (d.marche ? ' marche' : '')}>{admin && <div className="commandes"><button className="start" disabled={d.marche} onClick={() => agir('direct/start')}>{ICONES.marche}START</button><button className="stop" disabled={!d.marche && !E.travail} onClick={() => agir(E.travail ? 'arreter' : 'direct/stop')}>{ICONES.arret}STOP</button></div>}
    <p className="voyant"><i/><span><b>{E.travail || (d.marche ? 'Recherche en cours' : 'À l’arrêt')}</b><small>{d.marche ? duree : 'START lance la recherche des défauts'}</small></span></p>
    <div className="vehicule">{ICONES.badge}{d.vehicule ? <><span><small>Véhicule {d.ligne?.passage && <Chrono p={d.ligne.passage} cadence={d.ligne.cadence_s}/>}</small><Plaque v={d.vehicule}/></span>{admin && <button onClick={() => agir('direct/vehicule', {numero: ''})}>Changer</button>}</>
      : admin ? <form onSubmit={async e => { e.preventDefault(); if (await agir('direct/vehicule', {numero: num})) setNum('') }}><input value={num} onChange={e => setNum(e.target.value)} placeholder={`Montrer le ${E.badge == 'tous' ? 'badge' : 'BDG'}, ou écrire le numéro`} aria-label="Numéro du véhicule" maxLength="20" autoComplete="off" autoCapitalize="characters"/><button disabled={num.trim().length < 3}>Valider</button></form> : <span><small>Véhicule</small>Aucun badge lu</span>}</div><Son/>
    {admin && <button className="photo" ref={eclair} disabled={!d.cameras.some(c => c.etat == 'direct')} onClick={async () => { if (await agir('direct/photo')) eclair.current?.animate([{background: '#fff', color: '#000'}, {}], 450) }}>{ICONES.photo}Photo</button>}</footer>
}

/** Jour ou nuit : le choix reste sur cet ordinateur. */
function Theme() {
  const [nuit, setNuit] = useState(document.documentElement.dataset.theme == 'nuit')
  const changer = () => { const v = nuit ? 'jour' : 'nuit'; document.documentElement.dataset.theme = v; localStorage.setItem('theme', v); setNuit(!nuit) }
  return <button className="theme" aria-pressed={nuit} title={nuit ? 'Écran clair' : 'Écran sombre'} aria-label="Écran sombre" onClick={changer}>{nuit ? ICONES.jour : ICONES.nuit}</button>
}

function Heure() {
  const [h, setH] = useState(new Date()); useEffect(() => { const t = setInterval(() => setH(new Date()), 1000); return () => clearInterval(t) }, [])
  return <time>{h.toLocaleTimeString('fr-FR')}<small>{h.toLocaleDateString('fr-FR')}</small></time>
}

/** Les pages, dans le bandeau. La marque de la page ouverte glisse d'un nom à l'autre. */
function Pages({liste, page}) {
  const nav = useRef(), marque = useRef()
  useLayoutEffect(() => {
    const f = () => { const a = nav.current?.querySelector('[aria-current]'); if (a) Object.assign(marque.current.style, {width: a.offsetWidth + 'px', transform: `translateX(${a.offsetLeft}px)`}) }
    f(); const o = new ResizeObserver(f); o.observe(nav.current); document.fonts?.ready.then(f); return () => o.disconnect()
  }, [page, liste.length])
  return <nav aria-label="Pages" ref={nav}><i className="marque" ref={marque}/>{liste.map(([k, x]) => <Lien key={k} vers={k == 'direct' ? '/' : '/' + k} aria-current={k == page ? 'page' : undefined}>{ICONES[k]}<span>{x[0]}</span></Lien>)}<a href="/ecran" target="_blank">{ICONES.ecran}<span>Grand écran</span></a></nav>
}

function Application() {
  const [chemin, setChemin] = useState(location.pathname), [session, setSession] = useState(null), [avis, setAvis] = useState([]), n = useRef(0), vus = useRef(null)
  const connecte = !!session?.utilisateur, [E, relire, panne] = useSuivi('etat', 800, connecte && chemin != '/ecran')
  const entree = useCallback(async () => { try { setSession(await (await fetch('/api/session')).json()) } catch { setTimeout(entree, 1500) } }, [])
  const annoncer = useCallback((texte, type = 'info') => { const k = ++n.current; setAvis(l => [...l.slice(-3), {k, texte, type}]); setTimeout(() => setAvis(l => l.filter(x => x.k != k)), 7000) }, [])
  const agir = useCallback(async (u, b = {}) => { try { const r = await api(u, b); relire(); return r } catch (e) { annoncer(e.message, 'alerte') } }, [relire, annoncer])
  const aller = useCallback(p => { history.pushState(null, '', p); setChemin(p.split('?')[0]) }, [])
  useEffect(() => { entree(); const f = () => setChemin(location.pathname), g = () => entree(); addEventListener('popstate', f); addEventListener('session', g); return () => { removeEventListener('popstate', f); removeEventListener('session', g) } }, [entree])
  useEffect(() => { // matériel branché ou débranché : une annonce par événement
    if (!E) return
    const l = E.materiel.evenements, d = l.at(-1)?.n || 0
    if (vus.current !== null) l.filter(e => e.n > vus.current).forEach(e => annoncer(e.texte, e.type))
    vus.current = d
  }, [E?.materiel.evenements, annoncer])
  const annonces = <div id="annonces" role="status">{avis.map(a => <div key={a.k} className={'annonce ' + a.type}>{a.texte}</div>)}</div>
  if (chemin == '/ecran') return <><GrandEcran session={session} agir={agir} annoncer={annoncer} aller={aller}/>{annonces}</>
  if (!session) return null
  if (!connecte) return <Connexion session={session} entree={entree}/>
  const admin = session.utilisateur.role == 'admin', cle = chemin.split('/')[1], page = PAGES[cle] && (admin || !PAGES[cle][2]) ? cle : 'direct', [titre, Page] = PAGES[page]
  document.title = `${titre} - ${session.nom}`
  if (!E) return <p className="attente">{panne || 'Ouverture...'}</p>
  const nav = Object.entries(PAGES).filter(([, x]) => admin || !x[2])
  return <Station.Provider value={{E, admin, agir, annoncer, aller, relire, nom: session.nom, relireSession: entree}}><div className="poste">
    <header className="rail"><Lien vers="/" className="maison"><img className="logo" src="/static/logo.png" alt="Logo"/><b>{session.nom}</b></Lien><Pages liste={nav} page={page}/>
      <Theme/><Heure/><p className="moi" title={session.utilisateur.nom}>{session.utilisateur.nom}<small>{admin ? 'Admin' : 'Lecture seule'}</small></p><button className="quitter" title="Quitter" aria-label="Quitter" onClick={async () => { await api('deconnexion', {}); entree() }}>{ICONES.sortir}<span>Quitter</span></button></header>
    <div className="corps">{E.simulation && <div className="bande">{E.essai ? <>SIMULATION : vidéo d’essai{admin && <button onClick={() => agir('essai', {oui: false})}>Revenir à la caméra</button>}</> : "SIMULATION : panneaux fabriqués par l'ordinateur, pas de vraies voitures"}</div>}
      {(panne || E.disque) && <div className="alerte" role="alert">{panne || E.disque}</div>}
      {E.direct.ligne?.repete && <div className="alerte" role="alert"><span>{E.direct.ligne.repete.nombre} véhicules de suite avec le même défaut : {TYPE[E.direct.ligne.repete.type].toLowerCase()}. Vérifier la ligne.</span></div>}
      <div className="page" key={page}><Page/></div><Commandes/></div>
    {annonces}</div></Station.Provider>
}
createRoot(document.getElementById('racine')).render(<Application/>)
