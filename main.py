# SPDX-License-Identifier: GPL-3.0-only
"""Universe Simulator. Start with launch.bat or python main.py."""

import sys
import traceback
from pathlib import Path


def prefer_performance_gpu():
    """Give Windows a simulator-specific executable before SDL initializes."""
    if sys.platform != "win32" or "--default-gpu" in sys.argv or sys.gettrace():
        return
    import filecmp
    import os
    import shutil
    import subprocess
    import winreg

    scripts = Path(__file__).resolve().parent / ".venv" / "Scripts"
    current = Path(sys.executable)
    if current.parent != scripts or current.name.lower() not in (
        "python.exe",
        "pythonw.exe",
    ):
        return
    base = Path(sys.base_prefix)
    source = base / current.name
    target = scripts / (
        "UniverseSimulatorW.exe"
        if current.stem.lower() == "pythonw"
        else "UniverseSimulator.exe"
    )
    try:
        if not target.exists() or not filecmp.cmp(source, target, shallow=False):
            shutil.copyfile(source, target)
        with winreg.CreateKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences"
        ) as prefs:
            try:
                winreg.QueryValueEx(prefs, str(target))
            except FileNotFoundError:
                winreg.SetValueEx(
                    prefs, str(target), 0, winreg.REG_SZ, "GpuPreference=2;"
                )
        env = os.environ.copy()
        env["PATH"] = str(base) + os.pathsep + env.get("PATH", "")
        result = subprocess.call(
            [str(target), "-B", str(Path(__file__).resolve()), *sys.argv[1:]], env=env
        )
        if result in (0, 1):
            raise SystemExit(result)
    except OSError:
        # Locked-down profiles and read-only environments use the default adapter.
        return


def window(size=None, hidden=False):
    import moderngl as gl
    import pygame as pg

    # Opt in before SDL creates its first window so Windows does not enlarge
    # a low-resolution copy of our framebuffer on high-DPI monitors.
    scale = 1.0
    if sys.platform == "win32":
        import ctypes

        try:
            user32 = ctypes.windll.user32
            user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
            scale = max(1.0, user32.GetDpiForSystem() / 96.0)
        except (AttributeError, OSError):
            pass
    pg.display.init()
    pg.font.init()
    if size is None:
        w, h = pg.display.get_desktop_sizes()[0]
        size = (
            min(round(1440 * scale), max(860, w - round(100 * scale))),
            min(round(900 * scale), max(570, h - round(110 * scale))),
        )
    pg.display.set_caption("Universe Simulator")
    pg.display.gl_set_attribute(pg.GL_CONTEXT_MAJOR_VERSION, 3)
    pg.display.gl_set_attribute(pg.GL_CONTEXT_MINOR_VERSION, 3)
    pg.display.gl_set_attribute(pg.GL_CONTEXT_PROFILE_MASK, pg.GL_CONTEXT_PROFILE_CORE)
    pg.display.set_mode(
        size, pg.OPENGL | pg.DOUBLEBUF | pg.RESIZABLE | (pg.HIDDEN if hidden else 0)
    )
    return gl.create_context(require=330)


def main():
    import pygame as pg
    from pygame._sdl2.video import Window

    from app import Atlas

    test = "--smoke" in sys.argv
    ctx = window(hidden=test)
    if sys.stdout:
        print("OpenGL renderer", ctx.info["GL_RENDERER"], flush=True)
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        win = Window.from_display_module()
    win.minimum_size = (860, 570)
    a = Atlas(ctx, test)
    a.window = win
    a.cam.dist = a.cam.goal = a.home_dist()
    clock = pg.time.Clock()
    paused = False
    frames = 0
    while a.running:
        dt = min(0.07, clock.tick(12 if paused else 60) * 0.001)
        for e in pg.event.get():
            if e.type == pg.WINDOWMINIMIZED:
                paused = True
            if e.type in (pg.WINDOWRESTORED, pg.WINDOWSHOWN):
                paused = False
            if e.type == pg.WINDOWFOCUSLOST:
                a.drag = None
            a.handle(e)
        if paused:
            continue
        a.tick(dt)
        a.render(clock.get_fps())
        pg.display.flip()
        frames += 1
        if test and frames == 10:
            break


def report(error):
    message = "The atlas could not start or continue. "
    if isinstance(error, ImportError):
        message += "Run install.bat to repair the local Python environment."
    elif isinstance(error, (OSError, ValueError, KeyError)):
        message += "Check that the data and shaders folders are intact. Extract the full project to a writable directory."
    else:
        message += "Check for an OpenGL 3.3 graphics driver and restart the app on the local display."
    message += "\n\n" + str(error)
    print(message, file=sys.stderr)
    try:
        Path(__file__).with_name("atlas-error.log").write_text(
            traceback.format_exc(), encoding="utf8"
        )
    except OSError:
        pass
    if sys.platform == "win32" and "--smoke" not in sys.argv:
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, message, "Universe Simulator", 16)


if __name__ == "__main__":
    prefer_performance_gpu()
    try:
        main()
    except Exception as exc:  # noqa: BLE001 - report unhandled errors at the UI boundary.
        report(exc)
        sys.exit(1)
    finally:
        if "pygame" in sys.modules:
            sys.modules["pygame"].quit()
