import {useState} from 'react'
import {Plaque} from './loupe.jsx'
import {Chiffre, jour as date, Lien, Panneau, pct, s, TYPE, useStation, useSuivi} from './outils.jsx'
export const duree = t => t == null ? '' : `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`
const SERIES = [['avec', 'Avec défaut'], ['sans', 'Aucun défaut vu'], ['incomplets', 'Pas assez regardé']], RESULTAT = {DEFAUT: ['no', 'Défaut vu'], RIEN_VU: ['vu', 'Aucun défaut vu'], INCOMPLET: ['av', 'Pas assez regardé']}
const rond = n => { const p = 10 ** Math.floor(Math.log10(Math.max(1, n))); return Math.max(4, [1, 2, 4, 5, 10].map(k => k * p).find(x => x >= n)) }
export const Legende = () => <p className="legende">{SERIES.map(([k, n]) => <span key={k} className={'serie ' + k}><i/>{n}</span>)}</p>

/** Colonnes empilées : les défauts en bas, sur la ligne de base, pour les comparer d'un coup d'œil. */
export function Colonnes({l, nom, objectif}) {
  const [sur, setSur] = useState(null), haut = rond(Math.max(1, objectif || 0, ...l.map(x => x.vehicules))), saut = Math.ceil(l.length / 14)
  const montrer = x => e => { const r = e.currentTarget.getBoundingClientRect(); setSur({x, g: Math.min(r.left + r.width / 2 + 12, innerWidth - 230), t: Math.max(8, r.top + 8)}) }
  return <div className="colonnes" role="img" aria-label={nom} onMouseLeave={() => setSur(null)}><div className="echelle" aria-hidden="true">{[1, .5, 0].map(k => <span key={k}>{haut * k}</span>)}</div>
    <div className="zone">{[1, .5].map(k => <hr key={k} style={{bottom: 100 * k + '%'}}/>)}{objectif > 0 && <p className="objectif" style={{bottom: 100 * objectif / haut + '%'}}><span>Objectif {objectif}/h</span></p>}
      {l.map((x, i) => <div className="colonne" key={x.jour || i + x.nom} style={{'--i': i}} onMouseEnter={montrer(x)}><div>{SERIES.filter(([k]) => x[k]).reverse().map(([k]) => <i key={k} className={'serie ' + k} style={{height: 100 * x[k] / haut + '%'}}/>)}</div><small>{i % saut == 0 ? x.nom : ''}</small></div>)}</div>
    {sur && <div id="bulle" style={{left: sur.g, top: sur.t}}>{`${sur.x.nom} : ${sur.x.vehicules} véhicule${s(sur.x.vehicules)}`}{SERIES.map(([k, n]) => `\n${n} : ${sur.x[k]}`)}</div>}</div>
}
const Tableau = ({l, titre}) => <div className="tab"><table><thead><tr><th>{titre}</th><th className="n">Véhicules</th><th className="n">Avec défaut</th><th className="n">Part</th><th className="n">Temps moyen</th></tr></thead><tbody>{l.map((x, i) => <tr key={i}><td>{x.nom}</td><td className="n">{x.vehicules}</td><td className="n">{x.avec}</td><td className="n">{x.vehicules ? pct(x.avec / x.vehicules) : ''}</td><td className="n">{duree(x.duree)}</td></tr>)}</tbody></table></div>

/** La journée de l'atelier : combien de véhicules, combien avec défaut, lesquels, et à quel rythme. */
export function Production() {
  const {admin} = useStation(), [j, setJ] = useState(''), [d, , err] = useSuivi('production?jour=' + j, 2500)
  if (!d) return <p className="aide">{err || 'Chargement...'}</p>
  const n = d.vehicules, max = Math.max(1, ...d.types.map(x => x[1])), objectif = d.cadence_s > 0 ? Math.round(3600 / d.cadence_s) : 0, lent = d.cadence_s > 0 && d.duree > d.cadence_s
  return <main className="production"><header><h1>Production</h1><p>{d.jour == d.aujourdhui ? (d.marche ? 'En direct' : 'Aujourd’hui, station à l’arrêt') : date(d.jour).slice(0, 10)}</p><span className="pousse"/><input type="date" value={d.jour} max={d.aujourdhui} onChange={e => setJ(e.target.value)} aria-label="Jour"/><button aria-pressed={d.jour == d.aujourdhui} onClick={() => setJ('')}>Aujourd’hui</button><a className="b start" href={`/rapport.xlsx?du=${d.jour}&au=${d.jour}`}>Excel</a></header>
    {d.simulation && <p className="simu">Cette journée contient des essais en SIMULATION : ce ne sont pas de vraies voitures.</p>}
    {d.panne && <p className="alerte ronde" role="alert"><span>{d.panne}. {d.attente} résultat{s(d.attente)} en attente : ils partiront tout seuls.</span></p>}
    <div className="tuiles"><div className="tuile"><span>Véhicules</span><b><Chiffre v={n}/></b><small>{d.repasses > 0 && `et ${d.repasses} retour${s(d.repasses)}`}</small></div><div className="tuile no"><span>Avec défaut</span><b><Chiffre v={d.avec}/></b><small>{n > 0 && pct(d.avec / n)}</small></div><div className="tuile"><span>Aucun défaut vu</span><b><Chiffre v={d.sans}/></b><small>{n > 0 && pct(d.sans / n)}{d.incomplets > 0 && `, ${d.incomplets} pas assez regardé${s(d.incomplets)}`}</small></div><div className={'tuile' + (lent ? ' av' : '')}><span>Temps moyen</span><b>{duree(d.duree) || '–'}</b><small>{d.cadence_s > 0 && `objectif ${duree(d.cadence_s)}`}</small></div></div>
    {!n && !d.jours.length ? <div className="vide"><h2>Aucun véhicule pour l’instant</h2><p>Cliquer sur START, puis montrer le badge du premier véhicule à la caméra. Chaque badge ouvre un nouveau véhicule et termine le précédent : les chiffres arrivent ici tout seuls.</p></div> : <>
      <div className="paire"><Panneau titre="Véhicules par heure">{d.heures.length ? <><Legende/><Colonnes l={d.heures} nom="Véhicules par heure et par résultat" objectif={objectif}/></> : <p className="aide">Aucun véhicule ce jour.</p>}</Panneau>
        <Panneau titre="Véhicules touchés, par défaut">{d.types.map(([t, c], i) => <div className="hb" key={t} style={{'--i': i}}><span>{TYPE[t]}</span><div><i style={{width: 100 * c / max + '%'}}/></div><b>{c}</b></div>)}{!d.types.length && <p className="aide">Aucun défaut.</p>}</Panneau></div>
      <div className="paire"><Panneau titre="14 derniers jours"><Legende/><Colonnes l={d.jours} nom="Véhicules par jour et par résultat"/><details><summary>Voir les chiffres</summary><Tableau l={d.jours} titre="Jour"/></details></Panneau>
        <Panneau titre="Par équipe">{d.equipes.length ? <Tableau l={d.equipes} titre="Équipe"/> : <p className="aide">Aucun véhicule ce jour.</p>}{admin && <p className="aide">Équipes et rythme : Réglages, Usine.</p>}</Panneau></div>
      <Panneau titre="Derniers véhicules" droite={d.derniers.length || ''}><div className="tab"><table><thead><tr><th>Véhicule</th><th>Arrivée</th><th className="n">Durée</th><th>Équipe</th><th>Résultat</th><th>Défauts</th><th/></tr></thead><tbody>{d.derniers.map(p => { const [c, t] = RESULTAT[p.resultat]; return <tr key={p.id}><td><Plaque v={p.vehicule}/></td><td>{p.debut.slice(11, 16)}</td><td className="n">{duree(p.duree)}</td><td>{p.equipe}</td><td><span className={'mot ' + c}>{t}</span></td><td>{p.types.map(x => TYPE[x]).join(', ')}</td><td className="n">{p.envoi == 1 && <small>À envoyer </small>}{p.defauts > 0 && <Lien vers={'/defauts?v=' + encodeURIComponent(p.vehicule)}>Photos</Lien>}</td></tr> })}</tbody></table></div></Panneau></>}</main>
}
