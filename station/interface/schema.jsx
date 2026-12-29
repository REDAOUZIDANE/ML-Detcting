import {useMemo, useState} from 'react'
import dessin from './schema.svg'
import {camera, Etat, s, useStation} from './outils.jsx'
export function Schema() {
  const {E, admin, agir, nom} = useStation(), [mode, setMode] = useState('lampes'), l = mode == 'lampes', oui = E.eclairage == mode, c = camera(E), n = E.materiel.ecrans
  const svg = useMemo(() => { // le même dessin sert aux deux montages
    const d = new DOMParser().parseFromString(dessin, 'text/html'), $ = i => d.getElementById(i)
    $(l ? 'lg' : 'lampes').remove(); if (!l) { $('t1').textContent = 'Écran LG'; $('t1b').textContent = '86 pouces' }
    return d.body.innerHTML.replace('@NOM@', nom.replace(/[<&>]/g, '')) }, [l, nom])
  const choisir = () => confirm('Changer de montage ? Il faudra photographier de nouveau les voitures bonnes et apprendre.') && agir('reglages', {eclairage: mode})
  return <div className="schema"><div className="onglets"><button aria-pressed={l} onClick={() => setMode('lampes')}>Lampes LED</button><button aria-pressed={!l} onClick={() => setMode('ecran')}>Écran LG : bosses aussi</button><button id="imprimer" onClick={() => print()}>Imprimer ou enregistrer en PDF</button></div>
    <article className="planche"><header><img className="logo" src="/static/logo.png" alt="Logo"/><h2>Schéma technique</h2><p>{l ? 'Une caméra pour détecter les rayures et les éclats' : 'Une caméra pour détecter les bosses, les rayures et les éclats'}</p></header><div dangerouslySetInnerHTML={{__html: svg}}/>
      <ol className="etapes"><li><b>Éclairer</b><span>{l ? 'Les lampes éclairent la portière.' : 'L’écran éclaire en blanc, puis avec des bandes.'}</span></li><li><b>Photographier</b><span>{l ? 'La caméra prend une photo.' : 'La caméra prend deux photos.'}</span></li><li><b>Comparer</b><span>Le logiciel IA compare avec les voitures bonnes.</span></li><li><b>Décider</b><span>Le défaut est entouré sur la photo.</span></li></ol><footer>Proposition de Reda OUZIDANE</footer></article>
    <section className="panneau"><h2>État du montage maintenant</h2><div><ul className="materiel ligne"><Etat c={E.eclairage == 'lampes' ? '' : E.lumiere.ouverte ? 'on' : E.simulation ? '' : 'off'} t={E.eclairage == 'lampes' ? 'Lampes LED' : 'Écran de lumière'} d={E.eclairage == 'lampes' ? 'À allumer à la main' : E.lumiere.ouverte ? 'Prêt' : 'Page Lumière fermée'}/><Etat c={c[0]} t="Caméra" d={c[1]}/><Etat c="on" t="Serveur" d="En marche"/><Etat c={n ? 'on' : ''} t="Écrans" d={n ? `${n} branché${s(n)}` : 'Inconnu'}/></ul>
      {admin && !oui && <p className="rang"><button className="principal" onClick={choisir}>Utiliser ce montage</button></p>}<p className="aide">{oui ? 'La station utilise ce montage.' : 'La station utilise l’autre montage. Changer demande un nouvel apprentissage.'}</p></div></section></div>
}
