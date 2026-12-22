# SPDX-License-Identifier: GPL-3.0-only
"""Run every Academy stop and diagram in a hidden OpenGL window."""

import pygame as pg

from app import Atlas
from main import window


def main():
    ctx = window((1280, 800), True)
    a = Atlas(ctx, True)
    ac = a.academy

    def frame():
        pg.event.pump()
        a.render()
        ctx.finish()
        assert ctx.error == "GL_NO_ERROR"

    def act(k, v=None):
        a.action(("academy", k, v))

    def key(code):
        a.handle(pg.event.Event(pg.KEYDOWN, key=code))

    def click(pos):
        a.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=a.ui.physical(pos)))
        a.handle(pg.event.Event(pg.MOUSEBUTTONUP, button=1, pos=a.ui.physical(pos)))

    def hit(action):
        rect = next(r for r, k in a.ui.actions if k == ("academy", action, None))
        click(rect.center)

    a.action("Y")
    frame()
    total = 0
    for i, book in enumerate(ac.books):
        act("start", i)
        for j, row in enumerate(book["chapters"]):
            assert a.selected == row["target"] and ac.active
            act("pause")
            a.tick(0.1)
            assert ac.paused
            act("pause")
            a.action("skip")
            frame()
            if j == 0:
                for t in [2, 0]:
                    act("tab", t)
                    frame()
                act("pin")
                act("pin")
            total += len(ac.steps)
            assert len(ac.steps) >= 3
            assert a.ui.maxscroll == 0
            hit("forward")
            assert ac.part == 1
            frame()
            assert a.ui.maxscroll == 0
            key(pg.K_LEFT)
            assert ac.part == 0
            key(pg.K_RETURN)
            key(pg.K_RIGHT)
            for page in range(2, len(ac.steps)):
                assert ac.part == page
                frame()
                assert a.ui.maxscroll == 0, (a.selected, ac.steps[page], a.ui.maxscroll)
                hit("forward")
        assert a.overlay == "review"
        frame()
        act("quiz")
        for j in range(5):
            frame()
            assert any(key == ("academy", "answer", j) for _, key in a.ui.actions)
            click((3, 3))
            click((a.ui.w // 2, a.ui.h // 2 - 180))
            key(pg.K_m)
            key(pg.K_i)
            assert a.overlay == "quiz" and ac.q == j and ac.answer is None
            act("answer", j)
            frame()
            hit("ask")
            frame()
            click((5, 5))
            assert a.overlay == "quiz" and ac.confirm
            hit("stay")
            assert ac.answer == j and ac.score == j + 1
            key(pg.K_ESCAPE)
            key(pg.K_ESCAPE)
            frame()
            hit("continue")
        assert ac.score == 5
        print(book["title"], "OK")
    act("quiz")
    key(pg.K_ESCAPE)
    frame()
    hit("leave")
    assert a.overlay == "review"
    for i in range(7):
        a.action("Y")
        act("filter", i)
        frame()
    # The two future epochs belong to the cosmic history course only.
    act("visit", (14, 0))
    a.action("skip")
    for name in [
        "Epochs",
        "Light",
        "Spectrum",
        "Redshift",
        "Expansion",
        "Flash",
        "Merger",
        "Stars",
        "Habitability",
    ]:
        act("lab", name)
        for i in range(
            {"Epochs": 13, "Light": 6, "Merger": 6, "Stars": 4}.get(name, 5)
        ):
            act("value", i)
            frame()
    for mode in [1, 2]:
        ac.mode = mode
        act("visit", (0, 0))
        a.action("skip")
        frame()
        for _ in range(len(ac.steps)):
            a.tick(100)
        assert ac.step == 1
        act("exit")
    print(total, "dialogue pages checked")
    pg.quit()


if __name__ == "__main__":
    main()
