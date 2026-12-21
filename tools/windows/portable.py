# SPDX-License-Identifier: GPL-3.0-only
"""Windows portable entry point. No interpreter or virtual environment lookup."""
import sys,os,subprocess,traceback
from pathlib import Path

def gpu():
 if '--default-gpu' in sys.argv or not getattr(sys,'frozen',False):return
 import winreg
 try:
  with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\DirectX\UserGpuPreferences') as prefs:
   try:winreg.QueryValueEx(prefs,sys.executable)
   except FileNotFoundError:
    winreg.SetValueEx(prefs,sys.executable,0,winreg.REG_SZ,'GpuPreference=2;')
    if '--gpu-ready' not in sys.argv:
     raise SystemExit(subprocess.call([sys.executable,*sys.argv[1:],'--gpu-ready']))
 except OSError:pass

def run():
 import main
 if '--benchmark' in sys.argv:
  import benchmark
 elif '--check' in sys.argv:
  import check
  check.check()
 elif '--journeys' in sys.argv:
  import journeys
  journeys.test_routes()
 elif '--academy' in sys.argv:
  import academy_checks
  academy_checks.main()
 elif '--cosmic' in sys.argv:
  import cosmic_checks
  cosmic_checks.main()
 elif '--formations' in sys.argv:
  import formation_checks
  formation_checks.main()
 elif '--pulsars' in sys.argv:
  import pulsar_checks
  pulsar_checks.main()
 elif '--audio-check' in sys.argv:
  from types import SimpleNamespace
  from app import Atlas
  import pygame as pg
  state = SimpleNamespace(prefs={}, audio_ok=False)
  for volume in (15, 0, 30):
   Atlas.music(state, volume)
   if not state.audio_ok or pg.mixer.music.get_busy() != bool(volume):
    raise RuntimeError("Music playback check failed")
  print("Playback, mute and resume passed:", state.music_title)
 else:main.main()

if __name__=='__main__':
 gpu()
 testing=any(k in sys.argv for k in ('--benchmark','--check','--journeys','--academy','--cosmic','--formations','--pulsars','--smoke','--audio-check'))
 if testing:sys.stdout=sys.stderr=open('diagnostics.log','w',encoding='utf8',buffering=1)
 try:
  run()
  if testing:print('Completed')
 except Exception:
  if testing:traceback.print_exc()
  else:
   import ctypes
   location=Path(os.environ.get('LOCALAPPDATA',os.getcwd()))/'MeridianAtlas'/'startup-error.log'
   try:
    location.parent.mkdir(exist_ok=True,parents=True)
    location.write_text(traceback.format_exc(),'utf8')
   except OSError:pass
   ctypes.windll.user32.MessageBoxW(0,'Please extract the complete ZIP and check the graphics driver. Diagnostic file: '+str(location),'Universe Simulator',16)
  sys.exit(1)
 finally:
  if 'pygame' in sys.modules:sys.modules['pygame'].quit()
