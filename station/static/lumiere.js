// La page confirme la lumière seulement quand l'écran l'a vraiment dessinée.
const z=document.getElementById('z'),t=document.getElementById('t');let affiche='',cle='';
const dessinee=()=>new Promise(f=>requestAnimationFrame(()=>requestAnimationFrame(f)));
async function suivre(){try{const r=await(await fetch('/api/lumiere?affiche='+affiche)).json(),k=r.mode+r.pas;if(k!=cle){z.style.background={blanc:'#fff',noir:'#000',bandes:`repeating-linear-gradient(90deg,#000 0 ${r.pas/2}px,#fff ${r.pas/2}px ${r.pas}px)`}[r.mode];cle=k}t.hidden=r.mode!='noir'||innerHeight>=screen.height-2;await dessinee();affiche=document.hidden?'':r.mode}catch(e){affiche=''}setTimeout(suivre,150)}
document.onclick=()=>document.documentElement.requestFullscreen().catch(()=>{});suivre();
