# SPDX-License-Identifier: GPL-3.0-only
import numpy as np, wave
from pathlib import Path
rate=22050
length=128*rate
mix=np.zeros((length,2))
rng=np.random.default_rng(512)
def note(start,seconds,key,amp,pan,pluck=False):
 t=np.arange(int(seconds*rate))/rate
 f=440*2**((key-69)/12)
 env=(1-np.exp(-t*12))*np.exp(-.68*t)*(1-t/seconds)**2 if pluck else np.sin(np.pi*t/seconds)**2
 phase=t*f*2*np.pi
 s=env*amp*(np.sin(phase+.22*np.sin(1.13*t))+.33*np.sin(phase*1.002+.7)+.14*np.sin(phase*2+.5*np.sin(t))+.055*np.sin(phase*(3.01 if pluck else 3)))
 for delay,gain,p in [(0,1,pan),(.47,.23,1-pan),(.91,.13,pan),(1.47,.09,1-pan)]:
  starti=int((start+delay)*rate)%length
  a=s[:,None]*np.sqrt([1-p,p])*gain
  n=min(len(t),length-starti)
  mix[starti:starti+n]+=a[:n]
  mix[:len(t)-n]+=a[n:]
for i,chord in enumerate([[38,45,52,53,60,69],[34,41,50,53,57,65],[41,48,52,57,60,67],[36,43,50,55,60,64],[38,45,52,53,60,65],[34,41,48,53,57,62],[31,43,50,53,58,69],[36,43,50,55,60,67]]):
 for j,k in enumerate(chord):
  note(i*16-6+j*.47,27,k,[.72,.44,.33,.25,.18,.12][j],rng.uniform(.22,.78))
 for j,k in enumerate([chord[4]+12,chord[5]+12,chord[3]+12,chord[2]+12]):
  note(i*16+[2,5.5,7,12][j],8,k,.14 if j!=1 else .09,rng.uniform(.16,.84),True)
dest=Path("assets/audio");dest.mkdir(exist_ok=True)
with wave.open(str(dest/'drift.wav'),'wb') as out:
 out.setparams((2,2,rate,0,'NONE','NONE'))
 out.writeframes(np.round(mix/np.max(abs(mix))*24500).astype('<i2').tobytes())
print(mix.shape,np.max(abs(mix[0]-mix[-1])))
