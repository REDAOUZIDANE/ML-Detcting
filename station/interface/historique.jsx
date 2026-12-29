import {useEffect, useRef, useState} from 'react'
import {Champ, fr, Panneau, s, useStation, useSuivi} from './outils.jsx'
const SORTES = {defauts: ['Photos des défauts', 'photo de défaut', 'photos de défauts'], videos: ['Vidéos', 'vidéo', 'vidéos'], controles: ['Contrôles et leurs rapports', 'contrôle', 'contrôles'], production: ['Production, un passage par véhicule', 'passage', 'passages']}
const place = o => o >= 1e9 ? fr((o / 1e9).toFixed(1)) + ' Go' : o >= 1e6 ? Math.round(o / 1e6) + ' Mo' : o ? 'moins de 1 Mo' : '', jj = d => d ? `${d.slice(8, 10)}/${d.slice(5, 7)}/${d.slice(0, 4)}` : '', et = l => l.length > 1 ? l.slice(0, -1).join(', ') + ' et ' + l.at(-1) : l[0]
const nb = n => n.toLocaleString('fr-FR'), ilya = n => { const d = new Date(); d.setDate(d.getDate() - n); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10) }

/** Avant d'effacer pour toujours : dire exactement ce qui part. Le bouton Annuler est choisi d'office. */
export function Confirmer({titre, bouton, faire, fermer, children}) {
  const boite = useRef(), [attend, setAttend] = useState(false)
  useEffect(() => { boite.current.showModal() }, [])
  return <dialog ref={boite} className="confirmer" onClose={fermer} onCancel={e => attend && e.preventDefault()} aria-labelledby="confirmer"><h2 id="confirmer">{titre}</h2>{children}
    <div className="rang"><button autoFocus disabled={attend} onClick={() => boite.current.close()}>Annuler</button><button className="danger plein" disabled={attend} onClick={async () => { setAttend(true); await faire(); boite.current?.close() }}>{attend ? 'Effacement...' : bouton}</button></div></dialog>
}

function Sauvegarde() {
  const {E, agir} = useStation(), cles = E.materiel.cles, [d, setD] = useState(''), v = d || cles[0] || ''
  return <Panneau titre="Sauvegarde"><p className="aide">Avant d'effacer, garder une copie sur une clé USB : comptes, réglages, références, photos et contrôles. Les vidéos n'y sont pas.</p><form className="rang" onSubmit={e => { e.preventDefault(); agir('sauvegarde', {dossier: v}) }}><Champ large nom={cles.length ? 'Clé USB détectée' : 'Dossier de la clé USB'}><input value={v} onChange={e => setD(e.target.value)} placeholder="Brancher une clé USB"/></Champ><button disabled={!!E.travail}>{E.travail == 'Sauvegarde' ? 'Sauvegarde en cours...' : 'Sauvegarder'}</button></form><p className="aide" style={{marginTop: 8}}>{([...E.journal].reverse().find(x => x.includes('Sauvegarde vérifiée')) || '').slice(10)}</p></Panneau>
}

/** Ce que la station garde, et l'effacement : tout, ou seulement ce qui est ancien. */
export function Historique() {
  const {E, agir, annoncer} = useStation(), [quand, setQuand] = useState('tout'), [jour, setJour] = useState(ilya(30)), [non, setNon] = useState([]), [sur, setSur] = useState(false)
  const avant = quand == 'tout' ? '' : quand == 'date' ? jour : ilya(+quand), [d, relire, err] = useSuivi('historique/garde?avant=' + avant, 0)
  if (!d) return <p className="aide note">{err || 'Chargement...'}</p>
  const choisis = Object.keys(SORTES).filter(k => !non.includes(k) && d.types[k].choisis > 0), octets = choisis.reduce((n, k) => n + d.types[k].octets_choisis, 0), total = Object.values(d.types).reduce((n, x) => n + x.octets, 0)
  const texte = et(choisis.map(k => `${nb(d.types[k].choisis)} ${SORTES[k][d.types[k].choisis > 1 ? 2 : 1]}`)), effacer = async () => { const r = await agir('historique/effacer', {quoi: choisis, avant}); if (r) annoncer(`Effacé : ${r.texte}` + (r.restes ? `. ${r.restes} fichier${s(r.restes)} encore ouvert${s(r.restes)} : fermer la vidéo, puis recommencer` : ''), r.restes ? 'alerte' : 'bon'); await relire() }
  return <><Panneau titre="Effacer l'historique" droite={`${place(total) || '0 Mo'} utilisés, ${fr(d.libre_go)} Go libres`}>
      <div className="rang"><span>Effacer</span><div className="segment" role="group" aria-label="Quelle période effacer">{[['tout', 'Tout'], ['7', 'Plus de 7 jours'], ['30', 'Plus de 30 jours'], ['date', 'Avant une date']].map(([k, n]) => <button key={k} aria-pressed={quand == k} onClick={() => setQuand(k)}>{n}</button>)}</div>{quand == 'date' && <input type="date" className="date" value={jour} max={ilya(0)} onChange={e => e.target.value && setJour(e.target.value)} aria-label="Effacer ce qui est avant cette date"/>}</div>
      <div className="tab"><table className="gardes"><thead><tr><th>Ce que la station garde</th><th className="n">Nombre</th><th className="n">Place</th><th>Depuis le</th><th className="n">À effacer</th></tr></thead><tbody>{Object.entries(SORTES).map(([k, [nom]]) => { const x = d.types[k], oui = !non.includes(k); return <tr key={k}><td><label className="coche"><input type="checkbox" checked={oui && x.choisis > 0} disabled={!x.choisis} onChange={() => setNon(l => oui ? [...l, k] : l.filter(y => y != k))}/>{nom}</label></td><td className="n">{nb(x.n)}</td><td className="n">{place(x.octets)}</td><td>{jj(x.depuis)}</td><td className="n"><b>{oui && x.choisis > 0 ? nb(x.choisis) : ''}</b></td></tr> })}</tbody></table></div>
      <div className="rang"><button className="danger" disabled={!choisis.length || !!E.travail} onClick={() => setSur(true)}>Effacer l'historique...</button><p className="aide" role="status">{E.travail ? `Attendre la fin : ${E.travail}` : choisis.length ? `${texte}${octets ? ', ' + place(octets) : ''}.` : 'Rien à effacer pour ce choix.'}</p></div>
      <p className="aide petite">Les comptes, les réglages, l'apprentissage et l'IA restent. La vidéo en cours et le véhicule devant la caméra restent aussi{d.attente > 0 && `, comme ${d.attente} résultat${s(d.attente)} qui attend${d.attente > 1 ? 'ent' : ''} de partir à l'usine`}. Sans rien faire, les photos et vidéos partent toutes seules après {d.jours} jours : ce délai se change dans Programme.</p></Panneau>
    <Sauvegarde/>
    {sur && <Confirmer titre="Effacer pour toujours ?" bouton="Effacer pour toujours" faire={effacer} fermer={() => setSur(false)}><p>{avant ? `Avant le ${jj(avant)} : ` : 'Tout l’historique : '}<b>{texte}</b>{octets ? `, ${place(octets)}` : ''}.</p><p className="aide">Impossible de revenir en arrière. En cas de doute, faire d'abord une sauvegarde.</p></Confirmer>}</>
}
