# SPDX-License-Identifier: GPL-3.0-only
import sys,time,hashlib,json,cProfile,pstats,os
from pathlib import Path

import numpy as np, pygame as pg
from main import window
from app import Atlas
clock=time.perf_counter
ctx=window((1440,900), True)
import ctypes as ct
buf=ct.create_string_buffer(1440*900*4)
print(ctx.info['GL_RENDERER'],pg.display.get_window_size())
ms=0
pg.time.get_ticks=lambda:ms
pg.mouse.get_pos=lambda:(15,410)
t=clock()
a=Atlas(ctx,True)
print('initial GL status',ctx.error)
ctx.finish()
print('init',clock()-t)
out={}
profile=cProfile.Profile()
for scene in ['Milky Way','Still','Andromeda Galaxy','Solar System','Earth','Saturn','map','photo','travel']:
 a.overlay=None
 if scene=='Milky Way': a.action('R')
 elif scene=='Still': pass
 elif scene in ['map','photo']: a.overlay=scene
 elif scene=='travel': a.choose('Milky Way',True)
 else:a.choose(scene,True)
 a.tick(22)
 def frame(j):
  global ms
  ms+=16
  pg.event.pump()
  if scene=='travel' and j==0:a.choose('Andromeda Galaxy',True)
  if scene not in ['Still','map','photo','travel']:a.cam.turn(1,0,1)
  a.tick(10/96 if scene=='travel' and j>=0 else 1/60)
  a.render()
  ctx.finish()
 frame(-2)
 ms+=800
 for i in range(10):frame(-1)
 times=[]
 hashes=[]
 cpu=time.process_time()
 for i in range(96):
  t=clock()
  frame(i)
  times.append((clock()-t)*1000)
  if i in (0,47,95):
   assert ctx.error=='GL_NO_ERROR','render'
   ct.windll.opengl32.glReadPixels(0,0,1440,900,0x1908,0x1401,buf)
   hashes.append(hashlib.sha256(buf).hexdigest())
   assert ctx.error=='GL_NO_ERROR','read'
 print(scene, np.round([np.mean(times),np.percentile(times,95),1000/np.mean(times)],2))
 out[scene]=dict(ms=times,hashes=hashes,cpu=time.process_time()-cpu)
 if 'profile' in sys.argv:
  profile.enable()
  for i in range(12):frame(-1)
  profile.disable()
 err=ctx.error
 assert err=='GL_NO_ERROR',err
Path('benchmark.json').write_text(json.dumps(out))
if 'profile' in sys.argv:pstats.Stats(profile).strip_dirs().sort_stats('tottime').print_stats(22)
pg.quit()
