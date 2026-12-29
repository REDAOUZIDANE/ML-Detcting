// Icônes dessinées pour la station : un trait de même épaisseur partout.
const T = ({children}) => <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{children}</svg>
export const ICONES = {
  direct: <T><path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3"/><circle cx="12" cy="12" r="3.2"/></T>,
  defauts: <T><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7 15.5 14.5 8M10.5 17 17 10.5"/></T>,
  enregistrements: <T><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m10.5 9.2 4.4 2.8-4.4 2.8z"/></T>,
  reglages: <T><path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/></T>,
  rapports: <T><path d="M4 20h16M7 16v-5M12 16V5M17 16V9"/></T>,
  utilisateurs: <T><circle cx="9" cy="8" r="3.2"/><path d="M3.5 19c.6-3.2 2.7-5 5.500-5s4.900 1.800 5.500 5M16 5.300a3 3 0 0 1 0 5.500M17.500 14.300c1.700.7 2.700 2.300 3 4.700"/></T>,
  production: <T><path d="M3 20V10l6 4v-4l6 4V5h6v15z"/><path d="M8 17h.01M12 17h.01M16 17h.01"/></T>,
  ecran: <T><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M9 20h6M12 16v4"/></T>,
  photo: <T><path d="M4 8h3l1.500-2.500h7L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.300"/></T>,
  plein: <T><path d="M4 9V5a1 1 0 0 1 1-1h4M15 4h4a1 1 0 0 1 1 1v4M20 15v4a1 1 0 0 1-1 1h-4M9 20H5a1 1 0 0 1-1-1v-4"/></T>,
  sortir: <T><path d="M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4M9.500 8 5.500 12l4 4M6 12h9"/></T>,
  son: <T><path d="M4 9.500v5h3.500L12 18.500v-13L7.500 9.500zM15.500 9a4.200 4.200 0 0 1 0 6M18.200 6.500a8 8 0 0 1 0 11"/></T>,
  muet: <T><path d="M4 9.500v5h3.500L12 18.500v-13L7.500 9.500zM16 9.500l5 5M21 9.500l-5 5"/></T>,
  marche: <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor" aria-hidden="true"><path d="M7.500 4.800v14.400a.8.8 0 0 0 1.220.680l11.500-7.200a.8.8 0 0 0 0-1.360l-11.500-7.200a.8.8 0 0 0-1.220.680z"/></svg>,
  arret: <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor" aria-hidden="true"><rect x="5.500" y="5.500" width="13" height="13" rx="1.500"/></svg>,
  jour: <T><circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600l1.400 1.400M17 17l1.400 1.400M18.400 5.600 17 7M7 17l-1.400 1.400"/></T>,
  nuit: <T><path d="M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500z"/></T>,
  cadre: <T><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><rect x="8.500" y="9" width="7" height="6" rx=".5"/></T>,
  lampe: <T><path d="M9 17.500h6M10 20.500h4M12 3.500a6 6 0 0 0-3.500 10.900c.6.500.9 1 .9 1.600h5.200c0-.6.3-1.100.9-1.600A6 6 0 0 0 12 3.500z"/></T>,
  badge: <T><rect x="5" y="6" width="14" height="15" rx="2"/><path d="M10 6V3h4v3M9 11h6M9 14.500h6"/></T>,
}
