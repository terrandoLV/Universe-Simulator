# SPDX-License-Identifier: GPL-3.0-only
"""In-memory name index and keyboard-accessible result list."""

import unicodedata

import pygame as pg

from interface import DARK, EDGE, HOVER, SUB, WHITE
from objects import CATEGORIES, CON


def folded(s):
    return "".join(
        x for x in unicodedata.normalize("NFKD", s).casefold() if x.isalnum()
    )


class Search:
    def __init__(self, atlas):
        self.atlas = atlas
        self.index = {}
        for n, o in atlas.items():
            names = [n] + o["aliases"]
            if o["category"] == CON:
                names += [m["name"] for m in o["members"].values()]
                names += ["HIP " + i for i in o["members"]]
            self.index[n] = [(folded(x), x) for x in names]
        self.filters = ["All", "Favorites", "Recent"] + CATEGORIES
        self.category = "All"
        self.cursor = self.offset = 0
        self.page = 7

    def reset(self, category="All"):
        self.category = category
        self.cursor = self.offset = 0

    def matches(self, a):
        k = self.category
        q = folded(a.query)
        pool = a.prefs[k.lower()] if k in ("Favorites", "Recent") else self.atlas
        found = []
        for n in pool:
            if n not in self.index:
                continue
            if k in CATEGORIES and k not in (
                self.atlas[n]["category"],
                self.atlas[n].get("group"),
            ):
                continue
            candidates = [
                (0 if x == q else 1 if x.startswith(q) else 2, i, name)
                for i, (x, name) in enumerate(self.index[n])
                if q in x
            ]
            if candidates:
                rank, i, alias = min(candidates)
                found.append((rank, i, n, alias))
        if q:
            literal = a.query.strip().casefold()
            found.sort(key=lambda item: (item[2].casefold() != literal, *item))
        elif k in CATEGORIES:
            found.sort(key=lambda item: folded(item[2]))
        return found

    def key(self, a, e):
        if e.key == pg.K_ESCAPE:
            a.overlay = None
        elif e.key in (pg.K_UP, pg.K_DOWN):
            self.cursor = max(
                0,
                min(
                    len(self.matches(a)) - 1,
                    self.cursor + (1 if e.key == pg.K_DOWN else -1),
                ),
            )
        elif e.key in (pg.K_RETURN, pg.K_KP_ENTER):
            hits = self.matches(a)
            if hits:
                a.choose(hits[self.cursor][2], True)
        elif e.key == pg.K_TAB:
            self.reset(
                self.filters[
                    (self.filters.index(self.category) + 1) % len(self.filters)
                ]
            )
        else:
            if e.key == pg.K_BACKSPACE:
                a.query = a.query[:-1]
            elif getattr(e, "unicode", "").isprintable() and len(a.query) < 65:
                a.query += e.unicode
            self.cursor = self.offset = 0

    def draw(self, a):
        u = a.ui
        w = min(795, u.w - 50)
        x = (u.w - w) // 2
        results = self.matches(a)
        self.page = max(2, min(9, (u.h - 358) // 44))
        u.box((x, 73, w, 256 + self.page * 44), DARK, EDGE)
        for i, k in enumerate(self.filters):
            r = pg.Rect(
                x + 12 + (i % 6) * ((w - 21) // 6),
                86 + 37 * (i // 6),
                (w - 21) // 6 - 4,
                31,
            )
            u.button(r, k, ("filter", k), k == self.category, px=14)
        u.button((x + 12, 274, 90, 28), "Library", "I", px=14)
        u.label(f"{len(results)} RESULTS", x + 116, 289, 13, WHITE, True)
        u.label(
            "↑ ↓   Browse      Enter   Travel      Esc   Close",
            x + w - 18,
            289,
            13,
            SUB,
            False,
            "midright",
        )
        self.offset = max(0, min(self.offset, len(results) - self.page))
        self.offset = min(self.offset, self.cursor)
        if self.cursor >= self.offset + self.page:
            self.offset = self.cursor - self.page + 1
        for j, (_, i, n, alias) in enumerate(
            results[self.offset : self.offset + self.page]
        ):
            r = pg.Rect(x + 13, 308 + j * 44, w - 29, 41)
            if j + self.offset == self.cursor or r.collidepoint(u.mouse):
                u.box(r, HOVER, None)
            u.label(n, r.x + 12, r.centery, 16, WHITE, True, limit=w * 0.45)
            u.label(
                alias if i else self.atlas[n]["category"],
                r.right - 13,
                r.centery,
                14,
                WHITE if i else SUB,
                False,
                "midright",
                w * 0.4,
            )
            u.actions.append((r, ("result", n)))
        if not results:
            msg = "No matches. Try a shorter name or another filter."
            if not a.query and self.category == "Favorites":
                msg = "Choose Add to favorites on any object panel."
            if not a.query and self.category == "Recent":
                msg = "Travel to an object to see it here."
            u.label(msg, x + w // 2, 348, 16, SUB, False, "center")
        if len(results) > self.page:
            h = self.page * 44
            u.box(
                (
                    x + w - 12,
                    308 + h * self.offset / len(results),
                    3,
                    max(12, h * self.page / len(results)),
                ),
                WHITE,
                None,
            )
