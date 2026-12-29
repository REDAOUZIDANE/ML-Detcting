#version 300 es
precision highp float; precision highp int;
uniform vec2 R, DEC, ZUV; uniform vec3 CO, CT; uniform float FOV, SX, SI, DIM, ROUE; uniform int NS; out vec4 O;
#define Z0 min(NS-1,0)
// ---------- outils : tout est lisse, pour que les reflets glissent sans cassure ----------
float X(float a,float b,float k){return max(a,b)+k*log(1.+exp(-abs(a-b)/k));}
float N(float a,float b,float k){return min(a,b)-k*log(1.+exp(-abs(a-b)/k));}
float S(float t){return 1./(1.+exp(-t));}
float P(float x,float k){return x>30.*k?x:k*log(1.+exp(x/k));}
float G(float x){return exp(-x*x);}
float box2(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float seg(vec2 p,vec2 a,vec2 b){vec2 u=p-a,v=b-a;return length(u-v*clamp(dot(u,v)/dot(v,v),0.,1.));}
float seg3(vec3 p,vec3 a,vec3 b){vec3 u=p-a,v=b-a;return length(u-v*clamp(dot(u,v)/dot(v,v),0.,1.));}
float h1(float n){return fract(sin(n*127.1)*43758.5453);} float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float bruit(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float U(float x){return smoothstep(-.10,.10,x-ZUV.x)*smoothstep(-.10,.10,ZUV.y-x);} // zone éclairée en ultraviolet
const int NV=8; uniform vec2 V[NV];
float vitres(vec2 p){float d=dot(p-V[0],p-V[0]),s=1.;for(int i=Z0,j=NV-1;i<NV;j=i,i++){vec2 e=V[j]-V[i],w=p-V[i],b=w-e*clamp(dot(w,e)/dot(e,e),0.,1.);d=min(d,dot(b,b));bvec3 c=bvec3(p.y>=V[i].y,p.y<V[j].y,e.x*w.y>e.y*w.x);if(all(c)||all(not(c)))s=-s;}return s*sqrt(d);}
const vec2 AV=vec2(-1.335,.358), AR=vec2(1.335,.358);
const vec2 BOSSE=vec2(.615,.880), RAYURE=vec2(-.27,.845), ECLAT=vec2(-1.02,.925), COLLE=vec2(.98,.73), FINES=vec2(.50,.665);
float roue(vec2 p){return min(length(p-AV),length(p-AR));}
// ---------- la carrosserie ----------
float caisse(vec3 p){
  float z=abs(p.z),x=p.x,y=p.y,r=roue(p.xy),ax=abs(x),zz=z*z,z6=zz*zz*zz;
  float w=.903-.0066*x*x-.25*P(y-.985-.008*x,.0065)-.030*P(.82-y,.05);
  w-=.0115*G((y-.575)/.130)*S((1.02-ax)/.030); w+=.021*G((ax-1.335)/.40)*S((1.0-y)/.040);
  w+=.0085*S((.478-r)/.0032)+.0085*S((.440-y)/.0032);
  float h=1.121+.017*(x+1.)-.066*pow(P(-1.02-x,.10),2.)-.042*(zz-.70)+.009*S((.60+.05*(x+1.6)-z)/.017)*S((-1.12-x)/.05);
  float xn=-2.155+.075*zz+.13*z6+.42*P(y-.992,.010)+.55*P(.405-y,.02), xt=2.150-.055*zz-.12*z6-.34*P(y-1.075,.012)-.40*P(.44-y,.03);
  float d=X((z-w)*.96,(xn-x)*.92,.050); d=X(d,(x-xt)*.94,.045); d=X(d,(y-h)*.98,.0135); d=X(d,.292-y,.010);
  float wc=.851-.415*(y-1.12)-.012*(x-.4)*(x-.4), c=(z-wc)*.923;
  c=X(c,y-(1.546-.031*(x-.50)*(x-.50)-.050*zz),.027);
  float xe=x-.165*zz,xa=x+.120*zz; c=X(c,dot(vec2(xe+.985,y-1.115),vec2(-.518,.855)),.012); c=X(c,dot(vec2(xa-1.915,y-1.460),vec2(.936,.351)),.012);
  d=N(d,max(c,1.02-y),.0050);
  if(p.z>0.){vec2 u=p.xy-BOSSE;d+=.0042*exp(-dot(u,u)/(.054*.054));}                      // la bosse : un vrai creux dans la tôle
  float q=.52-z; d=X(d,-max(length(p.xy-AV)-.404,q),.0035); return X(d,-max(length(p.xy-AR)-.404,q),.0035);}
float motif(vec2 q){float s=0.;q*=mat2(cos(ROUE),sin(ROUE),-sin(ROUE),cos(ROUE));vec2 u=vec2(q.x+q.y,q.y-q.x)*.70711;for(int k=Z0;k<4;k++){u=vec2(u.y,-u.x);float a=smoothstep(.0,.004,u.x-(u.y>.05?.030:.078))*smoothstep(.0,.004,.232-length(u));s=max(s,a*smoothstep(.0025,-.0025,min(abs(u.y-.018)-.0125,min(abs(u.y+.050)-.0115,min(abs(u.y-.098)-.0125,abs(u.y+.118)-.010)))));}return s;}
vec3 repere(vec3 p){vec2 c=p.x<0.?AV:AR;return vec3(p.xy-c,abs(p.z));}
float pneu(vec3 p){vec3 q=repere(p);float r=length(q.xy);vec2 e=vec2(r-.318,abs(q.z-.770)-.078);float d=min(max(e.x,e.y),0.)+length(max(e,0.))-.038;return max(d,-max(r-.240,.70-q.z));}
float jante(vec3 p){vec3 q=repere(p);float r=length(q.xy);if(r>.30||abs(q.z-.80)>.12)return max(r-.242,abs(q.z-.79)-.10);float s=r<.24?motif(q.xy):0.;s=max(s,smoothstep(.226,.230,r));s=max(s,smoothstep(.066,.062,r));return max(r-.2415,(q.z-(.868-.020*(1.-r*r/.058)-.016*(1.-s))))*.75;}
float retro(vec3 p){vec3 q=vec3(p.x+.715,p.y-1.190,abs(p.z)-1.012);q.x+=.20*q.z;q.y-=.05*q.z;q.y+=.10*q.x;float d=X(length(max(abs(q)-vec3(.022,.024,.072),0.))-.054,q.x-.038,.006);return min(d,seg3(vec3(p.x,p.y,abs(p.z)),vec3(-.715,1.128,.80),vec3(-.735,1.142,.955))-.017);}
float poignees(vec3 p){float z=abs(p.z)-.905;vec3 h=vec3(.074,.004,.003);vec3 a=p.x<.45?vec3(p.x-.045,p.y-.968,z):vec3(p.x-.900,p.y-.984,z);return length(max(abs(a)-h,0.))-.0125;}
float barres(vec3 p){float x=p.x,y=1.510-.031*(x-.50)*(x-.50)+.056*S((x+.13)/.032)*S((1.50-x)/.040);return max(length(vec2((p.y-y)*.80,abs(p.z)-.572+.018*(x+.2)))-.0145,abs(x-.70)-.93);}
float carte(vec3 p){float d=caisse(p);if(p.y<.80&&roue(p.xy)<.60)d=min(d,min(pneu(p),jante(p)));if(p.y>1.02)d=min(d,min(retro(p),barres(p)));if(p.y>.9&&p.y<1.05)d=min(d,poignees(p));return d;}
vec4 normale(vec3 p,float e){vec4 n=vec4(0.);for(int i=Z0;i<5;i++){vec3 k=i==4?vec3(0.):.5773*(2.*vec3((((i+3)>>1)&1),((i>>1)&1),(i&1))-1.);float f=carte(p+k*e);n+=vec4(k*f,i==4?-4.*f:f);}return vec4(normalize(n.xyz),abs(n.w)*1.5/(e*e));} // la normale, et la courbure
float marcher(vec3 o,vec3 d,float t,float fin){ // on n'avance que dans la boîte qui contient la voiture
  vec3 m=1./d,a=(vec3(-2.25,0.,-1.16)-o)*m,b=(vec3(2.25,1.64,1.16)-o)*m,c=min(a,b),e=max(a,b);t=max(t,max(c.x,max(c.y,c.z)));float f=min(fin,min(e.x,min(e.y,e.z)));if(t>f)return fin+1.;
  for(int i=Z0;i<140;i++){float h=carte(o+d*t);if(h<.00022*max(1.,t*.5))return t;t+=h*.82;if(t>f)return fin+1.;}return t;}
// ---------- le tunnel de lumière : des arches de LED autour de la voiture ----------
const float PAS=.82; const vec3 BLANC=vec3(.92,.97,1.06), VIOLET=vec3(.20,.035,1.05);
vec3 lumiere(vec3 o,vec3 d,float flou){
  float f0=mix(.05,.42,pow(1.-abs(d.y),4.)),ref=mix(1.,f0,smoothstep(-flou*1.3-.002,flou*1.3+.002,-d.y));if(d.y<0.){float t=-o.y/d.y;vec3 q=o+d*t;if(abs(q.z)<4.4){o=q;flou+=.03;}d.y=-d.y;}
  vec2 q=o.zy,v=d.zy;float l=max(length(v),1e-3),t=0.;for(int i=Z0;i<9;i++)t+=max(-box2(q+v*t-vec2(0.,1.45),vec2(4.4,1.95),1.3),0.)/l;
  float x=o.x+d.x*t,b=flou*t,loin=smoothstep(9.,3.5,abs(x)),haut=.75+.5*smoothstep(1.,3.2,o.y+d.y*t);
  float n=floor(x/PAS+.5)*PAS,k=.040+b,u=mix(U(n),U(x),smoothstep(.12,.42,b)); float r=mix(smoothstep(k,k*.25,abs(x-n))*.040/k*1.2,.08/PAS,smoothstep(.12,.42,b))*loin*haut;
  float s=exp(-pow((x-SX)/(.055+b),2.))*.055/(.055+b)*SI; vec3 c=mix(BLANC*5.2,VIOLET*2.0,u),f=mix(BLANC*7.5,VIOLET*13.,max(U(SX-.2),U(SX+.2)));
  return ref*DIM*(c*r+f*s+mix(vec3(.010,.013,.022),vec3(.004,.0015,.016),u)*loin);}
float occlusion(vec3 p,vec3 n){float o=0.,k=1.;for(int i=Z0+1;i<6;i++){float h=.012+.055*float(i);o+=(h-max(min(carte(p+n*h),p.y+n.y*h+.02),0.))*k;k*=.72;}return clamp(1.-1.9*o,0.,1.);}
// ---------- les défauts, à leur vraie taille ----------
float trait(vec2 p,vec2 a,vec2 b,float c,float e){vec2 v=b-a;float l=length(v);v/=l;vec2 u=p-a;float s=dot(u,v),n=dot(u,vec2(-v.y,v.x))-c*sin(3.1416*clamp(s/l,0.,1.))-.0006*sin(s*210.);float f=smoothstep(0.,.10*l,s)*smoothstep(l,.82*l,s);return smoothstep(e,e*.35,abs(n))*f;}
float rayure(vec2 p,float px){float e=max(.0011,px*.8),f=max(.0007,px*.7);return max(min(1.,.0011/e*1.5)*trait(p,RAYURE+vec2(-.085,.020),RAYURE+vec2(.090,-.022),.007,e),.6*min(1.,.0007/f*1.5)*trait(p,RAYURE+vec2(-.050,.0085),RAYURE+vec2(.062,-.0225),.006,f));}
float eclat(vec2 p,float px){vec2 u=p-ECLAT;float a=atan(u.y,u.x),e=max(.0012,px);return smoothstep(.0052+e*.5,.0052-e*.5,length(u)*(1.+.22*sin(3.*a+1.)+.13*sin(7.*a)));}
float fines(vec2 p,float px){float m=0.,e=max(.00055,px*.6);for(int i=Z0;i<9;i++){float f=float(i);vec2 a=FINES+vec2(-.085+.12*h1(f+3.),-.040+.095*h1(f+9.)),b=a+vec2(.050+.07*h1(f+5.),-.030+.055*h1(f+7.));m=max(m,(.45+.55*h1(f+2.))*trait(p,a,b,.004,e));}return m*min(1.,.00055/e*1.8);}
float colle(vec2 p){vec2 u=(p-COLLE)/vec2(.034,.020);float b=bruit(p*85.)*.55+bruit(p*210.)*.3;return smoothstep(1.05,.70,length(u)+.55*(b-.4))*(.55+.75*b);}
// ---------- matières ----------
float lettres(vec2 p){float d=1e3;vec2 q=p-vec2(-.0555,0.); // F I A T
  d=min(d,min(box2(q-vec2(-.009,0.),vec2(.0048,.034),.001),min(box2(q-vec2(.002,.029),vec2(.0145,.005),.001),box2(q-vec2(0.,.003),vec2(.012,.0045),.001)))); q=p-vec2(-.0215,0.);d=min(d,box2(q,vec2(.0048,.034),.001));
  q=p-vec2(.0125,0.);d=min(d,min(min(seg(q,vec2(-.0135,-.031),vec2(-.002,.031))-.0045,seg(q,vec2(.0135,-.031),vec2(.002,.031))-.0045),box2(q-vec2(0.,-.010),vec2(.009,.0042),.001)));
  q=p-vec2(.050,0.);return min(d,min(box2(q,vec2(.0048,.034),.001),box2(q-vec2(0.,.029),vec2(.0165,.005),.001)));}
float pixels(vec2 p,float px){vec2 q=vec2(abs(p.x),p.y);float r=floor((q.y+.0465)/.031);if(r<0.||r>2.)return 0.;float y=q.y+.0465-(r+.5)*.031,x=q.x-.115+mod(r,2.)*.062,n=floor(x/.124),u=x-(n+.5)*.124;return smoothstep(max(.0016,px),.0,box2(vec2(u,y),vec2(.041,.0055),.002))*step(.0,n)*step(q.x,.83);}
struct M{vec3 c;float metal,vernis,rug;vec3 e;};
M matiere(vec3 p,vec3 n,float px){
  float z=abs(p.z),r=roue(p.xy),uv=U(p.x),dc=caisse(p);M m=M(vec3(.215,.250,.485)*mix(1.,.46,uv),1.,1.,.20,vec3(0.));bool cote=p.z>0.;
  M noir=M(vec3(.006,.006,.008),0.,1.,.12,vec3(0.)),mat=M(vec3(.020,.021,.024),0.,.10,.55,vec3(0.)),verre=M(vec3(.0035,.0045,.007),0.,1.,.02,vec3(0.)),argent=M(vec3(.52,.54,.58),1.,.25,.26,vec3(0.));
  if(p.y<.80&&r<.60&&min(pneu(p),jante(p))<dc+.0008){vec3 q=repere(p);float l=length(q.xy);if(l>.2425){m=M(vec3(.040,.040,.044),0.,.10,.6,vec3(0.));m.c*=1.-.5*smoothstep(.0035,.0,abs(l-.280))-.5*smoothstep(.0025,.0,abs(l-.330));return m;}
    if(l<.064){vec2 t=(p.xy-(p.x<0.?AV:AR))*mat2(cos(ROUE),sin(ROUE),-sin(ROUE),cos(ROUE));if(lettres(t*1.45)<0.)return argent;return noir;}
    float s=motif(q.xy);if(s>.5||l>.231){m=argent;m.c=vec3(.66,.68,.72);m.rug=.16;return m;}noir.c=vec3(.005);noir.vernis=.6;return noir;}
  if(p.y>1.02){if(barres(p)<dc+.0008)return argent;if(retro(p)<dc+.0008)return noir;} if(p.y>.9&&p.y<1.05&&poignees(p)<dc+.0006)return noir;
  if(p.x>1.55&&p.y>1.175&&p.x>1.885-.60*(p.y-1.12)){if(p.y>1.458){noir.rug=.10;return noir;}return verre;} if(p.x>1.70&&p.y>1.468)return noir;
  if(p.y>1.125){
    if(abs(n.z)>.45&&p.x<1.5){float v=vitres(p.xy)-.024;if(v<.002){float pilier=abs(p.x-(.205+.02*(p.y-1.3)))-.043,fil=abs(p.x-1.005+.10*(p.y-1.3))-.0075;if(v>-.013||pilier<0.||fil<0.){noir.rug=.10;noir.vernis=.75;return noir;}return verre;}}

    if(n.x<-.30&&p.x<-.15){float b=.765-(p.y-1.12)*.47,g=max(z-b,max(1.140-p.y,p.y-1.492));if(g<-.020)return verre;if(g<.0)return noir;}
  }
  if(p.x<-1.70&&(n.x<-.25||z>.70)&&p.y<1.005){float y=p.y,g=max(z-.845,abs(y-.938)-.0490);g=min(g,box2(vec2(z-.690,y-.872),vec2(.085,.028),.008)); // face avant
    if(p.x<-1.84&&g<0.){m=noir;float a=pixels(vec2(p.z,y-.938),px);if(lettres(vec2(p.z,y-.938)*.90)<0.&&z<.09){m=argent;m.e=vec3(.55,.58,.64)*mix(1.,.25,uv);}else if(z>.10)m.e=a*mix(vec3(1.3,1.4,1.6),vec3(6.0,6.4,7.2),smoothstep(.50,.60,z))*mix(1.,.25,uv);return m;}
    if(n.x<-.5){if(z<.50&&abs(y-.757)<.022)return mat;if(z<.60&&abs(y-.545)<.080){m=mat;if(abs(fract((y-.465)/.040)-.5)<.15&&fract(z/.135+.5)>.16)m=argent;return m;}if(z<.58&&abs(y-.375)<.030)return argent;}}
  if(p.x>1.75&&n.x>.30){float y=p.y;if(abs(y-1.01)<.050&&z<.84&&z>.10&&pixels(vec2(p.z,y-1.01),px)>.4){m=noir;m.e=vec3(3.4,.22,.12)*mix(1.,.3,uv);return m;}if(y<.60){if(y>.33&&y<.41&&z<.66)return argent;return mat;}}
  if(r<.477&&p.y>.30)return noir; if(p.y<.4385){if(abs(p.y-.418)<.0045&&abs(p.x)<.84)return argent;return mat;}
  float j=1e3;if(z>.70&&p.y<1.16){vec2 q=p.xy;j=min(seg(q,vec2(-.86,.44),vec2(-.835,.80)),seg(q,vec2(-.835,.80),vec2(-.755,1.15))); // joints des portes, trappe, capot
    j=min(j,seg(q,vec2(.212,.44),vec2(.205,1.15)));if(q.x<1.075&&q.y<.93&&q.y>.44)j=min(j,abs(length(q-AR)-.575));j=min(j,seg(q,vec2(1.066,.866),vec2(1.215,1.18)));if(cote)j=min(j,abs(box2(q-vec2(1.50,1.000),vec2(.085,.070),.022)));}
  if(p.x<-1.03&&n.y>.5)j=min(j,abs(z-(.748+.05*smoothstep(-1.,-2.,p.x))));
  float e=max(.0021,px*.75),g=smoothstep(e,e*.45,j)*min(1.,.0030/px);m.c*=1.-.96*g;m.metal*=1.-g;m.vernis*=1.-.95*g;
  if(cote&&abs(n.z)>.5){float a=rayure(p.xy,px),b=eclat(p.xy,px),pr=exp(-pow((p.x-SX)/.22,2.))*SI,k=colle(p.xy);m.e+=a*mix(vec3(.34,.36,.40)*(.60+2.4*pr),vec3(.04,.26,.36),uv)*DIM;m.vernis*=1.-.8*a;m.c=mix(m.c,vec3(.80,.78,.74),b);m.metal*=1.-b;m.vernis*=1.-.9*b;m.e+=b*vec3(.30,.295,.28)*(1.-uv)*DIM;
    m.e+=uv*(fines(p.xy,px)*vec3(.14,1.25,1.5)+k*vec3(.18,1.35,.85)+b*vec3(.5,1.5,1.8));m.c=mix(m.c,m.c*.94,k*(1.-uv)*.5);}
  return m;}
vec3 eclairer(vec3 p,vec3 n,vec3 d,M m,float px,float courbe){
  float o=occlusion(p,n),c=clamp(dot(-d,n),0.,1.),f=.04+.80*pow(1.-c,5.)*smoothstep(.0,.16,c),uv=U(p.x);vec3 r=reflect(d,n),amb=mix(BLANC*.34,VIOLET*.05,uv)*DIM*(.55+.45*n.y);
  float etale=min(max(courbe-1.5,0.)*px*1.3/max(c,.12),.8); // une surface trÃ¨s courbe Ã©tale le reflet : pas de lignes en pointillÃ©
  vec3 k=m.c*(1.-m.metal)*amb*o+m.metal*m.c*amb*.42*mix(o,1.,.25);
  for(int i=Z0;i<3;i++){vec3 g=i==0?m.metal*m.c*.95*mix(o,1.,.25):i==1?m.metal*m.c*.62*mix(o,1.,.25):vec3(m.vernis*f*mix(o,1.,.35)*1.05);if(max(g.r,max(g.g,g.b))<.002)continue;k+=g*lumiere(p,i==1?normalize(r+n*.7):r,max(i==0?m.rug:i==1?.55:.0025,etale));}
  return k+m.e;}
vec3 rayon(vec3 o,vec3 d,float px0){vec3 total=vec3(0.),poids=vec3(1.); // le rayon, puis son reflet sur le sol
  for(int k=Z0;k<2;k++){float fin=k==0?16.:5.,t=marcher(o,d,k==0?.05:.01,fin),s=d.y<0.?-o.y/d.y:1e3;
    if(t<fin&&t<s){vec3 p=o+d*t;float px=k==0?px0*t:.004;vec4 n=normale(p,max(.0009,px*.8));M m=matiere(p,n.xyz,px);total+=poids*eclairer(p,n.xyz,d,m,px,n.w)*(k==0?1.:.7*exp(-p.y*1.3));break;}
    if(k==0&&s<30.){vec3 p=o+d*s,n=normalize(vec3((bruit(p.xz*9.)-.5)*.006,1.,(bruit(p.xz*9.+7.)-.5)*.006)),r=reflect(d,n);float f=.045+.80*pow(1.-clamp(-d.y,0.,1.),4.),a=1.,u=U(p.x);
      for(int i=Z0;i<5;i++){float h=.05*float((i+1)*(i+1));a=min(a,.10+.90*clamp(carte(p+vec3(0,h,0))/h*1.05,0.,1.));}
      float ligne=smoothstep(.012,.0,abs(abs(p.z)-1.45))*step(abs(p.x),5.),loin=smoothstep(13.,4.,length(p.xz));
      total+=loin*(vec3(.013,.015,.021)*mix(vec3(1.),VIOLET*.5,u)*DIM*a*2.2+ligne*DIM*mix(vec3(.10,.12,.17),vec3(.02,.006,.09),u)*a);poids*=loin*f*mix(a,1.,.25);o=p+n*.002;d=r;continue;}
    total+=poids*lumiere(o,d,k==0?.0012:.012)*(k==0?.55:1.);break;}
  return total;}
void main(){
  vec3 a=normalize(CT-CO),b=normalize(cross(a,vec3(0,1,0))),h=cross(b,a);float k=tan(FOV*.5),px=2.*k/R.y;vec3 c=vec3(0.);
  for(int i=Z0;i<NS*NS;i++){vec2 e=(vec2(i%NS,i/NS)+.5)/float(NS),q=(2.*(gl_FragCoord.xy-.5+e)-R)/R.y+DEC;vec3 l=min(rayon(CO,normalize(a+k*(q.x*b+q.y*h)),px),vec3(40.));c+=l/(1.+.5*max(l.r,max(l.g,l.b)));}
  c/=float(NS*NS);O=vec4(c/max(1.-.5*max(c.r,max(c.g,c.b)),.03),1.);}
