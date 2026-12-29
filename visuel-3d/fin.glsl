#version 300 es
precision highp float; uniform sampler2D T; uniform vec2 R; uniform float GR; out vec4 O;
vec3 flou(vec2 u,float n){vec2 e=exp2(n)/R;vec3 c=vec3(0.);for(int i=0;i<9;i++){vec2 k=vec2(i%3-1,i/3-1);c+=textureLod(T,u+k*e*.8,n).rgb*(k.x==0.?2.:1.)*(k.y==0.?2.:1.);}return c/16.;}
void main(){vec2 u=gl_FragCoord.xy/R,v=u-.5;vec3 c=texelFetch(T,ivec2(gl_FragCoord.xy),0).rgb;c+=.050*flou(u,2.)+.045*flou(u,3.)+.040*flou(u,4.)+.034*flou(u,5.)+.026*flou(u,6.);
  c*=1.-.45*dot(v,v);c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);c=pow(clamp(c,0.,1.),vec3(1./2.2));c+=(fract(sin(dot(gl_FragCoord.xy+GR*91.,vec2(12.9898,78.233)))*43758.5453)-.5)/220.;O=vec4(c,1.);}
