"use strict";
const C=["#137e76","#316ca5","#b57425","#9d4052"];
const M0=12.1233565691,EB0=18.9128791815,ES0=21.9231791381;
const $=id=>document.getElementById(id), val=id=>Number($(id).value);
const lin=(a,b,n=201)=>Array.from({length:n},(_,i)=>a+(b-a)*i/(n-1));
const db=x=>10*Math.log10(x);
const pct=x=>(100*x).toFixed(3)+"%";
const fmt=x=>Number.isFinite(x)?x.toFixed(3):"∞";
function metric(id,entries){$(id).innerHTML=entries.map(([l,v])=>'<div class="metric"><span>'+l+'</span><strong>'+v+'</strong></div>').join("");}
function label(id,value){$(id+"Val").textContent=value;}
function chart(id,opt){
 const compact=typeof window!=="undefined" && window.matchMedia("(max-width: 620px)").matches;
 const W=compact?440:660,H=315,x0=72,x1=W-20,y0=18,y1=260;
 const xf=x=>x0+(x-opt.xmin)/(opt.xmax-opt.xmin)*(x1-x0);
 const yf=y=>y1-(y-opt.ymin)/(opt.ymax-opt.ymin)*(y1-y0);
 let s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+opt.title+'"><title>'+opt.title+'</title>';
 for(const x of opt.xticks){const px=xf(x);s+='<line x1="'+px+'" x2="'+px+'" y1="'+y0+'" y2="'+y1+'" stroke="#e2e9ec"/><text x="'+px+'" y="279" font-size="12" text-anchor="middle" fill="#3e505c">'+(opt.xfmt?opt.xfmt(x):Number(x.toFixed(2)))+'</text>';}
 for(const y of opt.yticks){const py=yf(y);s+='<line x1="'+x0+'" x2="'+x1+'" y1="'+py+'" y2="'+py+'" stroke="#e2e9ec"/><text x="'+(x0-8)+'" y="'+(py+4)+'" font-size="12" text-anchor="end" fill="#3e505c">'+(opt.yfmt?opt.yfmt(y):Number(y.toFixed(2)))+'</text>';}
 s+='<path d="M'+x0+' '+y0+'V'+y1+'H'+x1+'" fill="none" stroke="#647681"/>';
 for(const c of opt.series){
   if(c.stem){for(const [x,y] of c.points){if(Number.isFinite(y)){s+='<line x1="'+xf(x)+'" x2="'+xf(x)+'" y1="'+yf(opt.ymin)+'" y2="'+yf(y)+'" stroke="'+c.color+'" stroke-width="3"/><circle cx="'+xf(x)+'" cy="'+yf(y)+'" r="5" fill="'+c.color+'"/>';}}continue;}
   let p="",on=false;for(const [x,y] of c.points){if(!Number.isFinite(y)||y<opt.ymin||y>opt.ymax){on=false;continue;}p+=(on?" L":" M")+xf(x).toFixed(2)+","+yf(y).toFixed(2);on=true;}
   s+='<path d="'+p+'" fill="none" stroke="'+c.color+'" stroke-width="2.6" '+(c.dash?'stroke-dasharray="6 4"':'')+'/>';
 }
 if(Number.isFinite(opt.selected)){const px=xf(opt.selected);s+='<line x1="'+px+'" x2="'+px+'" y1="'+y0+'" y2="'+y1+'" stroke="#344954" stroke-dasharray="4 4"/>';}
 s+='<text x="'+((x0+x1)/2)+'" y="305" text-anchor="middle" fill="#17222c" font-size="13">'+opt.xlabel+'</text><text x="17" y="139" transform="rotate(-90 17 139)" text-anchor="middle" fill="#17222c" font-size="13">'+opt.ylabel+'</text></svg>';
 s+='<div class="legend">'+opt.series.map(c=>'<span><i class="swatch" style="background:'+c.color+'"></i>'+c.name+'</span>').join("")+'</div>';
 $(id).innerHTML=s;
}
function line(name,color,x,f,dash=false){return {name,color,points:x.map(v=>[v,f(v)]),dash};}
function ncdf(z){const x=Math.abs(z)/Math.sqrt(2),t=1/(1+.3275911*x);const e=1-(((((1.061405429*t-1.453152027)*t+1.421413741)*t-.284496736)*t+.254829592)*t)*Math.exp(-x*x);return .5*(1+(z>=0?1:-1)*e);}
function shOut(d,s){const m=M0-30*Math.log10(d/100);return s===0?(m<0?1:0):ncdf(-m/s);}
function gammaCdf(x,L){let term=1,sum=1;for(let i=1;i<L;i++){term*=x/i;sum+=term;}return Math.max(0,Math.min(1,1-Math.exp(-x)*sum));}
function ray(g){return -Math.expm1(-g);}
function rice(g,K){let x=(1+K)*g,t=Math.exp(-x),s=t,p=Math.exp(-K),v=p*Math.max(0,1-s);for(let j=1;j<65;j++){t*=x/j;s+=t;p*=K/j;v+=p*Math.max(0,1-s);}return Math.min(1,Math.max(0,v));}
function pdp(x,scale=1){let re=0,im=0;for(const [t,p] of [[0,4/7],[100,2/7],[300,1/7]]){let ph=2*Math.PI*x*1e6*t*1e-9*scale;re+=p*Math.cos(ph);im+=p*Math.sin(ph);}return Math.hypot(re,im);}
function crossing(th){let a=0,b=0;for(let k=1;k<=20000;k++){b=k*.001;if(pdp(b)<th)break;a=b;}for(let i=0;i<45;i++){let m=(a+b)/2;if(pdp(m)>=th)a=m;else b=m;}return (a+b)/2;}
const CB90=crossing(.9),CB50=crossing(.5);
function j0(z){let p=0;for(let i=0;i<192;i++)p+=Math.cos(z*Math.cos(2*Math.PI*(i+.5)/192));return p/192;}
function berRay(g){return .5/(1+g)/(1+Math.sqrt(g/(1+g)));}
function berMrc(g,L){let s=0;for(let i=0;i<120;i++){let q=Math.sin((i+.5)*Math.PI/240)**2;s+=(q/(q+g/L))**L;}return s/240;}
function berAwgn(g){let s=0;for(let i=0;i<120;i++)s+=Math.exp(-g/Math.sin((i+.5)*Math.PI/240)**2);return s/240;}
const ratio=d=>10**(-(M0-30*Math.log10(d/100))/10);
function joint(d,s,L){let sum=0;for(let i=0;i<=160;i++){const z=-8+i*.1;sum+=gammaCdf(L*ratio(d)*10**(-s*z/10),L)*Math.exp(-z*z/2)/Math.sqrt(2*Math.PI)*.1;}return sum;}
function stale(t,v){const r=j0(2*Math.PI*v*8*t/1000),gs=10**(ES0/10);return .5*(1-r*Math.sqrt(gs/(2+(2-r*r)*gs)));}
function u31(){let a=val("echo"),t=val("tau");label("echo",a.toFixed(2));label("tau",t+" ns");metric("m31",[["Minimum power gain",(20*Math.log10(1-a)).toFixed(2)+" dB"],["Maximum power gain",(20*Math.log10(1+a)).toFixed(2)+" dB"],["Ripple spacing",a===0?"No ripple":(1000/t).toFixed(2)+" MHz"]]);chart("p31",{title:"Two-path frequency response",xmin:-20,xmax:20,ymin:-30,ymax:10,xticks:[-20,-10,0,10,20],yticks:[-30,-20,-10,0,10],xlabel:"Baseband frequency (MHz)",ylabel:"Power gain (dB)",series:[line("Two-path response",C[0],lin(-20,20,501),f=>db(1+a*a+2*a*Math.cos(2*Math.PI*f*t/1000)))]});}
function u32(){let a=val("late");label("late",a.toFixed(3));let p=[1,.5,a].map(x=>x/(1.5+a)),t=[0,100,300],mean=p.reduce((s,v,i)=>s+v*t[i],0),rms=Math.sqrt(p.reduce((s,v,i)=>s+v*(t[i]-mean)**2,0));metric("m32",[["Mean excess delay",fmt(mean)+" ns"],["RMS delay spread",fmt(rms)+" ns"],["Maximum excess delay",(a===0?100:300)+" ns"]]);chart("p32",{title:"Power delay profile",xmin:0,xmax:330,ymin:0,ymax:.7,xticks:[0,100,200,300],yticks:[0,.2,.4,.6],xlabel:"Excess delay (ns)",ylabel:"Normalized path power",series:[{name:"PDP",color:C[0],points:t.map((v,i)=>[v,p[i]]),stem:true}]});}
function u33(){let s=val("scale");label("scale",s.toFixed(2)+"×");metric("m33",[["0.9 bandwidth",fmt(CB90/s)+" MHz"],["0.5 bandwidth",fmt(CB50/s)+" MHz"]]);let x=lin(0,20,501);chart("p33",{title:"Frequency correlation magnitude",xmin:0,xmax:20,ymin:0,ymax:1.02,xticks:[0,5,10,15,20],yticks:[0,.25,.5,.75,1],xlabel:"Frequency separation (MHz)",ylabel:"|Correlation|",series:[line("PDP correlation",C[0],x,f=>pdp(f,s)),line("0.9 threshold",C[2],x,()=>.9,true),line("0.5 threshold",C[1],x,()=>.5,true)]});}
function u34(){let d=val("shdist"),s=val("shsigma");label("shdist",d+" m");label("shsigma",s.toFixed(1)+" dB");metric("m34",[["Median received power",fmt(-77.0520080561-30*Math.log10(d/100))+" dBm"],["Raw margin",fmt(M0-30*Math.log10(d/100))+" dB"],["Outage",pct(shOut(d,s))],["99% margin",fmt(2.326347874*s)+" dB"]]);chart("p34",{title:"Shadow-only outage",xmin:20,xmax:250,ymin:0,ymax:100,xticks:[20,50,100,150,200,250],yticks:[0,25,50,75,100],xlabel:"Distance (m)",ylabel:"Outage (%)",selected:d,series:[line("Shadowing",C[1],lin(20,250,461),x=>100*shOut(x,s))]});}
function u35(){let K=val("K"),m=val("m");label("K",K.toFixed(1)+(K===0?" (Rayleigh limit)":" ("+db(K).toFixed(1)+" dB)"));metric("m35",[["Rayleigh P(gain < −10 dB)",pct(ray(.1))],["Rician P(gain < −10 dB)",pct(rice(.1,K))],["Nakagami P(gain < −10 dB)",pct(gammaCdf(m*.1,m))]]);let x=lin(-25,8,331);chart("p35",{title:"Normalized fading power CDF",xmin:-25,xmax:8,ymin:0,ymax:1.02,xticks:[-25,-20,-10,0,5],yticks:[0,.25,.5,.75,1],xlabel:"Gain (dB)",ylabel:"CDF",selected:-M0,series:[line("Rayleigh",C[1],x,g=>ray(10**(g/10))),line("Rician",C[0],x,g=>rice(10**(g/10),K)),line("Nakagami",C[2],x,g=>gammaCdf(m*10**(g/10),m))]});}
function u36(){let v=val("speed"),fc=val("fc"),h=val("horizon"),fd=v*fc*1e9/3e8;label("speed",v.toFixed(1)+" m/s");metric("m36",[["Maximum shift",fmt(fd)+" Hz"],["0.9 coherence time",fmt(101.9595708/fd)+" ms"],["0.5 coherence time",fmt(242.0975959/fd)+" ms"]]);let x=lin(0,h,301);chart("p36",{title:"Signed temporal correlation",xmin:0,xmax:h,ymin:-.5,ymax:1.02,xticks:lin(0,h,5),yticks:[-.5,0,.5,.9,1],xlabel:"Time separation (ms)",ylabel:"Correlation",series:[line("Clarke correlation",C[0],x,t=>j0(2*Math.PI*fd*t/1000)),line("0.9 threshold",C[2],x,()=>.9,true),line("0.5 threshold",C[1],x,()=>.5,true)]});}
function u37(){let e=val("eb"),L=val("L"),g=10**(e/10);label("eb",e.toFixed(1)+" dB");metric("m37",[["AWGN BER",berAwgn(g).toExponential(3)],["Rayleigh BER",berRay(g).toExponential(3)],["MRC BER",berMrc(g,L).toExponential(3)]]);let x=lin(0,25,251),lg=p=>p>0?Math.log10(p):NaN;chart("p37",{title:"Analytical BER versus average Eb/N0",xmin:0,xmax:25,ymin:-7,ymax:0,xticks:[0,5,10,15,20,25],yticks:[-7,-6,-5,-4,-3,-2,-1,0],yfmt:y=>"10^"+y,xlabel:"Average Eb/N0 (dB)",ylabel:"BER (log scale)",selected:e,series:[line("AWGN",C[1],x,q=>lg(berAwgn(10**(q/10)))),line("Rayleigh",C[2],x,q=>lg(berRay(10**(q/10)))),line("MRC",C[0],x,q=>lg(berMrc(10**(q/10),L)))]});}
function u38(){let d=val("dist"),s=val("sig"),L=val("branches"),p=joint(d,s,L);label("dist",d+" m");label("sig",s.toFixed(1)+" dB");metric("m38",[["Median power",fmt(-77.0520080561-30*Math.log10(d/100))+" dBm"],["Nominal Eb/N0",fmt(EB0-30*Math.log10(d/100))+" dB"],["Shadow-only outage",pct(shOut(d,s))],["Combined outage",pct(p)],["99% SNR availability",p<=.01?"Satisfied":"Not satisfied"]]);let x=lin(20,250,461);chart("p38",{title:"Combined outage versus distance",xmin:20,xmax:250,ymin:0,ymax:100,xticks:[20,50,100,150,200,250],yticks:[0,25,50,75,100],xlabel:"Distance (m)",ylabel:"SNR outage (%)",selected:d,series:[line("Shadow only",C[1],x,q=>100*shOut(q,s)),line("Joint shadow + Rayleigh MRC",C[2],x,q=>100*joint(q,s,L))]});}
function uAge(){let v=val("mv"),a=val("age");label("mv",v.toFixed(1)+" m/s");label("age",a.toFixed(1)+" ms");metric("mAge",[["Current CSI BER",pct(stale(0,v))],["Outdated CSI BER",pct(stale(a,v))]]);let x=lin(0,3,301);chart("pAge",{title:"CSI aging BER",xmin:0,xmax:3,ymin:0,ymax:.75,xticks:[0,.5,1,1.5,2,2.5,3],yticks:[0,.25,.5,.75],yfmt:y=>(100*y)+"%",xlabel:"CSI age (ms)",ylabel:"BER",selected:a,series:[line("Current CSI",C[0],x,()=>stale(0,v)),line("Outdated CSI",C[2],x,t=>stale(t,v))]});}
const groups=[[["echo","tau"],u31],[["late"],u32],[["scale"],u33],[["shdist","shsigma"],u34],[["K","m"],u35],[["speed","fc","horizon"],u36],[["eb","L"],u37],[["dist","sig","branches"],u38],[["mv","age"],uAge]];
for(const [ids,fn] of groups){for(const id of ids)$(id).addEventListener("input",fn);fn();}

if(typeof window!=="undefined"){window.addEventListener("resize",()=>{for(const [,fn] of groups)fn();});}
