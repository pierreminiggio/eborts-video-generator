import numpy as np, wave
w=wave.open('../a.wav'); n=w.getnframes(); sr=w.getframerate()
y=np.frombuffer(w.readframes(n),dtype=np.int16).astype(np.float32)/32768
FPS=25; hop=sr//FPS  # 882
nf=len(y)//hop
win=2048
win_f=np.hanning(win).astype(np.float32)
freqs=np.fft.rfftfreq(win,1/sr)
bands={'bass':(30,150),'mid':(150,2000),'high':(2000,9000)}
feat={k:np.zeros(nf,np.float32) for k in bands}
rms=np.zeros(nf,np.float32)
for i in range(nf):
    c=i*hop+hop//2
    seg=y[max(0,c-win//2):c+win//2]
    if len(seg)<win: seg=np.pad(seg,(0,win-len(seg)))
    s=np.abs(np.fft.rfft(seg*win_f))
    for k,(a,b) in bands.items():
        m=(freqs>=a)&(freqs<b); feat[k][i]=np.sqrt(np.mean(s[m]**2))
    rms[i]=np.sqrt(np.mean(seg**2))
def norm(x):
    x=x/np.percentile(x,98); return np.clip(x,0,1.5)
out={k:norm(v) for k,v in feat.items()}; out['rms']=norm(rms)
# onset of bass
b=out['bass']; on=np.maximum(0,np.diff(b,prepend=b[0]))
# beat grid fit
beat=60/130; best=None
for off in np.arange(0,beat,0.005):
    ts=np.arange(off,len(y)/sr,beat); idx=np.clip((ts*FPS).astype(int),0,nf-1)
    sc=on[idx].sum()
    if best is None or sc>best[0]: best=(sc,off)
print('beat offset',best[1])
out['onset']=on/np.percentile(on,98)
np.savez('audio_feat.npz',offset=best[1],**out)
bar=beat*4
# energy per bar
for bi in range(0,191):
    t0=best[1]+bi*bar
    a=int(t0*FPS); bb=int((t0+bar)*FPS)
    if bb>nf: break
    print(f'bar{bi:3d} t={t0:6.1f} rms={out["rms"][a:bb].mean():.2f} bass={out["bass"][a:bb].mean():.2f} high={out["high"][a:bb].mean():.2f}')
