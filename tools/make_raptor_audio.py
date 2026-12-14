#!/usr/bin/env python3
"""Renders audio/raptor-crash.mp3 – the sound for npsi-raptor-crash.html, timed to its timeline:
   0-4.3 s damaged jet engine (turbine whine spooling down, compressor stalls, wind rush, fire), pops at .9/1.8/2.7/3.4,
   4.3 impact + metal scrape, small cook-off pops, 6.2 big explosion (crack, blast, sub boom, rumble, debris), burning wreck to 15 s.
   python3 tools/make_raptor_audio.py  (needs numpy, scipy, ffmpeg)"""
import numpy as np, subprocess, sys, os
from scipy import signal
from scipy.io import wavfile
sr=44100; DUR=25.0; N=int(DUR*sr); rng=np.random.default_rng(7)
T=np.arange(N)/sr
T1,TB=4.3,6.2
L=np.zeros(N); Rr=np.zeros(N)
def pan_at(t): return float(np.clip(-0.85+1.45*min(max(t/T1,0),1),-1,1)) if t<T1 else 0.2
def put(sig,t0,pan=0.0,g=1.0):
    i=int(t0*sr); n=min(len(sig),N-i)
    if n<=0:return
    a=(pan+1)*np.pi/4
    L[i:i+n]+=sig[:n]*np.cos(a)*g; Rr[i:i+n]+=sig[:n]*np.sin(a)*g
def putv(sig,pan_arr,g=1.0):          # time-varying pan, sig spans whole timeline
    a=(pan_arr+1)*np.pi/4; L[:len(sig)]+=sig*np.cos(a)*g; Rr[:len(sig)]+=sig*np.sin(a)*g
def white(n): return rng.standard_normal(n)
def lp(x,f,o=4): return signal.sosfilt(signal.butter(o,min(f,sr/2-100),'lp',fs=sr,output='sos'),x)
def hp(x,f,o=4): return signal.sosfilt(signal.butter(o,f,'hp',fs=sr,output='sos'),x)
def bp(x,f0,f1,o=3): return signal.sosfilt(signal.butter(o,[f0,min(f1,sr/2-100)],'bp',fs=sr,output='sos'),x)
def sweep_lp(x,f0,f1,blocks=80):         # lowpass with exponentially moving cutoff (keeps filter state)
    out=np.zeros_like(x);zi=None;n=len(x);bs=max(1,n//blocks)
    for k in range(0,n,bs):
        f=f0*(f1/f0)**(k/n);sos=signal.butter(2,min(f,sr/2-100),'lp',fs=sr,output='sos')
        if zi is None: zi=np.zeros((sos.shape[0],2))
        out[k:k+bs],zi=signal.sosfilt(sos,x[k:k+bs],zi=zi)
    return out
def sweep_bp(x,c0,c1,bw=.5,blocks=80):
    out=np.zeros_like(x);zi=None;n=len(x);bs=max(1,n//blocks)
    for k in range(0,n,bs):
        c=c0*(c1/c0)**(k/n);sos=signal.butter(2,[c*(1-bw/2),min(c*(1+bw/2),sr/2-100)],'bp',fs=sr,output='sos')
        if zi is None: zi=np.zeros((sos.shape[0],2))
        out[k:k+bs],zi=signal.sosfilt(sos,x[k:k+bs],zi=zi)
    return out
def modal(n,freqs,decays,amps,exc_ms=3):
    ex=np.zeros(n); m=int(sr*exc_ms/1000); ex[:m]=rng.standard_normal(m)*np.hanning(m)
    out=np.zeros(n); tt=np.arange(n)/sr
    for fq,dc,a in zip(freqs,decays,amps):
        r=np.exp(-1/(dc*sr)); w=2*np.pi*fq/sr
        out+=a*signal.lfilter([np.sin(w)],[1,-2*r*np.cos(w),r*r],ex)
    return out/(np.abs(out).max()+1e-9)
def metal(n,base=None,dmul=1.0):
    base=base or rng.uniform(180,1400)
    ratios=np.array([1,2.32,3.9,5.7,7.4,9.6,12.1])*rng.uniform(.93,1.07,7)
    return modal(n,base*ratios,rng.uniform(.04,.5,7)*dmul,rng.uniform(.3,1,7)/np.arange(1,8)**.5)
def env(n,att,tau): t=np.arange(n)/sr; return np.minimum(t/max(att,1e-4),1)*np.exp(-t/tau)
def smooth(x,ms): k=int(sr*ms/1000); return np.convolve(x,np.ones(k)/k,'same')
def rand_gate(t0,t1,p_off0,p_off1,seg=(.04,.2)):
    g=np.ones(N); t=t0
    while t<t1:
        d=rng.uniform(*seg); p=p_off0+(p_off1-p_off0)*(t-t0)/(t1-t0)
        if rng.random()<p: g[int(t*sr):int((t+d)*sr)]=0
        t+=d
    return g

# ---------- 1. the engine (0 – 4.3 s, dying) ----------
fl=T<=T1
gate=smooth(rand_gate(.8,T1,.12,.8),12); gate[T<.8]=1; gate[T>T1+.05]=0
spool=np.where(T<1.6,700+300*(T/1.6),1000-110*np.clip(T-1.6,0,9)**1.1)               # rises, then spools down
warble=1+.012*np.sin(2*np.pi*(7+4*np.clip(T-1.6,0,5))*T)*(T>1.6)
f=spool*warble; ph=2*np.pi*np.cumsum(f)/sr
turb=sum(a*np.sin(h*ph+rng.uniform(0,6)) for h,a in [(1,1),(2,.5),(3,.35),(4,.22),(5,.15)])
turb*=0.6+0.4*np.sin(2*np.pi*31*T)                                                      # blade-passing flutter
turb=lp(turb,5200)
roar=bp(white(N),250,3200)*(.6+.4*gate)
lev=np.clip(.22+.78*(T/T1)**1.4,0,1)*fl
eng=(turb*.05*gate+roar*.85*gate)*lev
rumble=lp(white(N),160,2)*gate*lev*1.2
wind=hp(white(N),1400,2)*(np.clip(T/T1,0,1)**2.4)*fl*.22
wind=smooth(wind,3)+hp(white(N),3500,2)*(np.clip(T/T1,0,1)**3)*fl*.08
pan_arr=np.array([pan_at(t) for t in T[::441]]); pan_arr=np.interp(T,T[::441],pan_arr)
putv(eng+rumble,pan_arr,1.0); putv(wind,pan_arr,1.0)
# spool-down whine after the engines tear off
t0=T1; n=int(1.1*sr); tt=np.arange(n)/sr; fw=380*np.exp(-tt/.45)+60
wh=sweep_bp(white(n),1500,160,.06)*np.exp(-tt/.4)*.6; put(wh,t0,.2)
# compressor-stall bangs where the engine drops out
prev=1
for i in range(int(1.2*sr),int(T1*sr),int(.01*sr)):
    if prev==1 and gate[i]<.3 and rng.random()<.45:
        n=int(.09*sr); b=lp(white(n),700)*env(n,.002,.025)*.9+np.sin(2*np.pi*70*np.arange(n)/sr)*env(n,.003,.05)*.6
        put(b,i/sr,pan_at(i/sr),.55)
    prev=1 if gate[i]>.5 else 0

# ---------- 2. fire crackle (grows through the fall, roars after the explosion) ----------
def crackle(t0,t1,r0,r1,g0,g1,pan_fn=None):
    t=t0
    while t<t1:
        r=r0+(r1-r0)*(t-t0)/(t1-t0); t+=rng.exponential(1/max(r,1)); u=(t-t0)/(t1-t0); gg=g0+(g1-g0)*u
        n=int(rng.uniform(.002,.02)*sr); c=hp(white(n),rng.uniform(600,3500),2)*env(n,.0004,n/sr/3.5)
        put(c,t,(pan_fn(t) if pan_fn else pan_at(t))+rng.uniform(-.25,.25),gg*rng.uniform(.3,1))
        if rng.random()<.06:
            n=int(rng.uniform(.12,.4)*sr); put(sweep_lp(white(n),1800,200,20)*env(n,.02,n/sr/3)*.6,t,pan_at(t),gg*.5)   # flare-up whoosh
crackle(1.1,T1,6,45,.05,.18)
crackle(T1,TB,55,80,.14,.2)
crackle(TB+.3,DUR-1,90,6,.24,.02)

# ---------- 3. explosions ----------
def pop(t,k):
    n=int(1.1*sr); tt=np.arange(n)/sr; p=pan_at(t)
    b=sweep_lp(white(n),2600,220,40)*env(n,.004,.16)*.9*k
    thump=np.sin(2*np.pi*np.cumsum(110*np.exp(-tt/.12)+42)/sr)*env(n,.003,.22)*.9*k
    sp=hp(white(n),2500,2)*env(n,.001,.03)*.5*k
    put(b+thump+sp,t,p,.8*k**.3)
for t,k in [(.9,.45),(1.8,.5),(2.7,.75),(3.4,.85),(T1+.5,.5),(4.8,.55),(5.45,.7),(5.9,.9)]: pop(t,k)

# impact
n=int(1.6*sr); tt=np.arange(n)/sr
imp=sweep_lp(white(n),5000,180,60)*env(n,.002,.14)*1.0
imp+=np.sin(2*np.pi*np.cumsum(68*np.exp(-tt/.25)+26)/sr)*env(n,.004,.45)*1.1
for b0 in (140,310,520,880): imp+=metal(n,b0,1.8)*.12                          # hull ringing (struck-metal modes)
imp+=np.sign(white(n))*lp(white(n),2500)*env(n,.001,.05)*.25                         # crunch
put(imp,T1,0.1,.95)
n=int(1.05*sr); tt=np.arange(n)/sr                                      # scrape along the ground (stick-slip)
sc=sweep_bp(white(n),3600,1100,.9)*(.55+.45*np.sin(2*np.pi*38*tt+3*np.sin(2*np.pi*5*tt)))*np.exp(-tt/.6)
sq=sweep_bp(white(n),2600,1200,.08)*np.exp(-tt/.5)*.9
put(sc*.5+sq,T1+.03,.15,.9)
for _ in range(34):                                                     # clanks and bits skittering
    t=T1+rng.uniform(.1,1.6); n=int(.35*sr); tt2=np.arange(n)/sr; fq=rng.uniform(300,3800)
    put(metal(n,fq,.5)*rng.uniform(.04,.2)+hp(white(n),2000,2)*env(n,.0005,.01)*.06,t,rng.uniform(-.2,.6))

# tearing metal: granular comb-filtered noise
n=int(1.4*sr); tt=np.arange(n)/sr; g=np.abs(smooth(white(n),6))
tear=lp(hp(white(n)*(g/g.max())**1.5,300),3800)*np.exp(-tt/.7)
d=int(sr/rng.uniform(180,260)); tear=tear+0.7*np.roll(tear,d); put(tear*1.6,T1+.02,.1,.8)
for _ in range(60):                                                  # glass / small shards
    t=T1+rng.uniform(.05,2.2); n=int(.25*sr)
    put(modal(n,rng.uniform(2500,7500,4),rng.uniform(.01,.06,4),[1,.7,.5,.4],1)*rng.uniform(.02,.1),t,rng.uniform(-.7,.9))
# the big one
def boom(t,k=1.0):
    n=int(8*sr); tt=np.arange(n)/sr; pan=.2
    crack=white(n)*env(n,.0003,.004)*1.0
    blast=sweep_lp(white(n),8000,110,120)*(np.minimum(tt/.004,1)*(.6*np.exp(-tt/.35)+.4*np.exp(-tt/1.4)))*1.0
    sub=np.tanh(2.2*np.sin(2*np.pi*np.cumsum(78*np.exp(-tt/1.1)+22)/sr))*(np.minimum(tt/.01,1)*(.7*np.exp(-tt/1.0)+.3*np.exp(-tt/3.2)))*1.2
    rum=lp(white(n),95,3)*np.minimum(tt/.25,1)*np.exp(-tt/2.4)*2.4
    roll=sweep_bp(white(n),900,180,1.6)*(np.minimum(tt/.35,1)*np.exp(-tt/1.1))*.9
    crumple=sweep_lp(white(n),3000,300,60)*np.minimum(tt/.08,1)*np.exp(-tt/.7)*(.6+.4*np.sin(2*np.pi*14*tt))*.5
    put((crack*.9+blast+sub+rum+roll+crumple)*k,t,pan,.95)
boom(TB); boom(TB+.34,.4); boom(TB+.78,.25)
for dl,k in ((.55,.18),(1.15,.1),(1.9,.06)):                       # slap-back off the surroundings
    n=int(3*sr); tt=np.arange(n)/sr; put(lp(white(n),400,3)*np.exp(-tt/.5)*np.minimum(tt/.02,1)*k*3,TB+dl,rng.uniform(-.6,.6))
# debris falling around afterwards
t=TB+.5
while t<TB+5.5:
    t+=rng.exponential(.045+.05*(t-TB)); n=int(.5*sr); tt=np.arange(n)/sr
    if rng.random()<.55:
        s=metal(n,rng.uniform(250,3000),.6)*.14
    else:
        fq=rng.uniform(70,220); s=np.sin(2*np.pi*np.cumsum(fq*np.exp(-tt/.05)+40)/sr)*np.exp(-tt/.08)*.2+lp(white(n),600)*env(n,.001,.03)*.2
    put(s*(1-(t-TB)/6.5),t,rng.uniform(-.8,.9),1.0)

# ---------- 4. room / air: synthetic stereo reverb on a share of the mix ----------
ir_n=int(3.2*sr); tt=np.arange(ir_n)/sr
irL=white(ir_n)*np.exp(-tt/.8); irR=white(ir_n)*np.exp(-tt/.8); irL=lp(irL,5000,2); irR=lp(irR,5000,2)
irL[:int(.02*sr)]=0; irR[:int(.02*sr)]=0
wl=signal.fftconvolve(L,irL)[:N]*.0025; wr=signal.fftconvolve(Rr,irR)[:N]*.0025
tail=np.clip(T/TB,0,1)                                                       # more air once things start blowing up
L2=L+wl*(0.3+.9*tail); R2=Rr+wr*(0.3+.9*tail)

# ---------- 4b. real recordings (audio/src/*.mp3, the user's files) layered over the synthesised bed ----------
SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','audio','src')
def load(name,tempo=1.0,semis=0.0,lpf=None,hpf=None):
    """decode, time-stretch (rubberband, pitch-preserving) and optionally pitch-shift/filter; returns (2,n) float"""
    fl=[]
    if tempo!=1.0 or semis: fl.append(f'rubberband=tempo={tempo}:pitch={2**(semis/12)}:transients=smooth')
    if hpf: fl.append(f'highpass=f={hpf}')
    if lpf: fl.append(f'lowpass=f={lpf}')
    cmd=['ffmpeg','-loglevel','error','-i',os.path.join(SRC,name),'-ar',str(sr),'-ac','2']
    if fl: cmd+=['-af',','.join(fl)]
    raw=subprocess.run(cmd+['-f','f32le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(raw,np.float32).reshape(-1,2).T.copy()
def lay(x,t0,gain,fin=.05,fout=.3,pan=0.0,ramp=None):
    n=x.shape[1]; i=int(t0*sr); lo=max(0,-i)
    x=x[:,lo:]; i=max(i,0); n=min(x.shape[1],N-i); x=x[:,:n].copy()
    e=np.ones(n); a=int(fin*sr); b=int(fout*sr)
    if a>0: e[:a]*=np.linspace(0,1,min(a,n))[:min(a,n)]
    if b>0 and n>b: e[-b:]*=np.linspace(1,0,b)
    if ramp is not None: e*=np.interp(np.arange(n)/sr,ramp[0],ramp[1])
    SL[i:i+n]+=x[0]*e*gain*(1-max(pan,0)); SR[i:i+n]+=x[1]*e*gain*(1+min(pan,0))
SL=np.zeros(N); SR=np.zeros(N)
FLY='flyby-explosion.mp3'; CRA='plane-crash-fireball.mp3'
# a) dive: flyby stretched ~1.25x over the descent, swelling in toward impact
fly=load(FLY,tempo=.8,lpf=9000)
lay(fly,0.0,.55,fin=.6,fout=.15,ramp=([0,1.5,3.2,T1],[.25,.4,.75,1.0]))
# b) deep rumble bed: flyby slowed 2.2x and dropped an octave, low-passed – sits under the whole thing
bed=load(FLY,tempo=.45,semis=-12,lpf=500)
bed=np.concatenate([bed,bed[:,::-1]],1)
lay(bed,0.3,.9,fin=1.5,fout=6,ramp=([0,T1,TB,TB+3,TB+12,DUR],[.2,.5,1.0,.7,.35,.0]))
# c) impact: plane-crash recording, hit lands on T1 (its first blast is ~0.35 s in)
imp=load(CRA,tempo=1.0)
lay(imp,T1-.38,.8,fin=.02,fout=.8)
# d) the same crash slowed 1.6x and low-passed for a heavy, longer ground-scrape / cook-off roll
slow=load(CRA,tempo=.62,lpf=2500)
lay(slow,T1+.05,.55,fin=.05,fout=1.2,pan=-.2)
# e) big explosion: crash recording stretched 1.5x, dropped 5 semitones, hitting at TB …
big=load(CRA,tempo=.66,semis=-5,lpf=6500)
lay(big,TB-.5,1.0,fin=.02,fout=1.5)
# … plus a very slow, very low copy for the sub weight, and a fresh unstretched copy for the crack
sub=load(CRA,tempo=.4,semis=-12,lpf=220)
lay(sub,TB-.35,1.1,fin=.02,fout=2.5)
crk=load(CRA,tempo=1.0,semis=-2,hpf=250)
lay(crk,TB-.36,.45,fin=.01,fout=.6,pan=.25)
# f) burning wreck: flyby stretched 3x, filtered to a crackly roar that dies away
wreck=load(FLY,tempo=.34,semis=-4,lpf=1800,hpf=60)
wreck=np.concatenate([wreck,wreck[:,::-1],wreck],1)
lay(wreck,TB+.6,.5,fin=1.2,fout=8,ramp=([TB,TB+4,TB+10,DUR],[1,.55,.25,.0]))

# ---------- 5. master ----------
def master(x): x=hp(x,22,2); x=np.tanh(x*1.15)/np.tanh(1.15); return x
L2,R2=master(L2*.55+SL*.9),master(R2*.55+SR*.9)
pk=max(np.abs(L2).max(),np.abs(R2).max()); L2/=pk; R2/=pk
fade=np.minimum(1,(DUR-T)/1.0); L2*=fade*.84; R2*=fade*.84
out=np.stack([L2,R2],1).astype(np.float32)
wav='/tmp/raptor_crash.wav'; wavfile.write(wav,sr,(out*32767).astype(np.int16))
dest=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(__file__),'..','audio','raptor-crash.mp3')
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',wav,'-codec:a','libmp3lame','-b:a','160k',dest],check=True)
print('wrote',dest,os.path.getsize(dest),'bytes',DUR,'s')
