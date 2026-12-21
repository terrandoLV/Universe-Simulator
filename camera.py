# SPDX-License-Identifier: GPL-3.0-only
import math

import numpy as np

from galaxy import SUN

# ICRS to Galactic, then turn both axes to put the Sun on +X.
EQ = np.array(
    [
        [0.0548755604, 0.8734370902, 0.4838350155],
        [-0.4941094279, 0.4448296300, -0.7469822445],
        [-0.8676661490, -0.1980763734, 0.4559837762],
    ]
)
MIN, MAX = 1e-14, 350e9


def direction(ra, dec):
    a, b = np.radians([ra, dec])
    return EQ @ np.array([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)])


def angles(v):
    x, y, z = v
    return math.atan2(x, -y), math.atan2(z, math.hypot(x, y))


class Camera:
    def __init__(self):
        self.mode = "Orbit"
        self.pos = np.zeros(3)
        self.dist = self.goal = 104000.0
        self.yaw, self.pitch = 0.11, 0.589
        self.fov = 50.0
        self.flight = None
        self.free_eye = None
        self.aim_eye = None
        self.shift = 0.0
        self.floor = MIN
        self.boost = 0.0
        self.speed_factor = 1.0
        self.update(0)

    def state(self):
        return (self.pos.copy(), self.dist, self.yaw, self.pitch, self.mode, self.fov)

    def go(
        self, pos, dist, yaw=None, pitch=None, mode="Orbit", fov=50.0, duration=1.45
    ):
        before = self.state()
        self.aim_eye = None
        self.floor = MIN
        self.free_eye = None
        if duration is None:
            span = max(self.dist, dist, np.linalg.norm(pos - self.pos))
            duration = (
                14
                if span > 1e10
                else 11
                if span > 400e6
                else 8
                if span > 8e6
                else 10
                if span > 8e5
                else 6.8
                if span > 4000
                else 4.9
                if span > 0.03
                else 4
                if span > 0.0001
                else 3
            ) / self.speed_factor
        self.mode = mode
        self.goal = float(np.clip(dist, MIN, MAX))
        yaw = self.yaw if yaw is None else yaw
        yaw = self.yaw + (yaw - self.yaw + math.pi) % (2 * math.pi) - math.pi
        pitch = self.pitch if pitch is None else pitch
        self.flight = [
            0.0,
            duration,
            before,
            (np.array(pos, float), self.goal, yaw, pitch, mode, fov),
        ]
        if before[4] == "Sky" and mode != "Sky":
            # Leave the Sun along the previous line of sight.
            az, el = angles(-self.forward)
            self.flight[2] = (SUN + self.forward, 1.0, az, el, "Orbit", before[5])
        if mode == "Sky":
            self.dist = self.goal
            self.pos = np.array(pos, float)
            self.flight[2] = self.state()

    def aim(self, point):
        """Reframe a selection in place, leaving translation for explicit travel."""
        delta = self.eye - point
        self.go(point, np.linalg.norm(delta), *angles(delta), duration=0.64)
        self.aim_eye = self.eye.copy()

    def sky(self, v, fov=65):
        yaw, pitch = angles(-EQ.T @ v)
        self.go(SUN, 1, yaw, pitch, "Sky", fov, 0.78)

    def cancel(self):
        self.aim_eye = None
        if self.flight:
            self.goal = self.dist
            self.flight = None

    def turn(self, dx, dy, sensitivity):
        self.cancel()
        scale = sensitivity * self.fov * 0.00009
        if self.mode == "Free":
            self.free_eye = self.eye.copy()
        self.yaw -= dx * scale
        self.pitch = float(np.clip(self.pitch + dy * scale, -1.569, 1.569))

    def zoom(self, ticks):
        self.cancel()
        if self.mode == "Sky":
            self.fov = float(np.clip(self.fov * math.exp(-ticks * 0.13), 7, 110))
        else:
            self.goal = float(
                np.clip(
                    self.goal * math.exp(-max(-100, min(100, ticks)) * 0.18),
                    self.floor,
                    MAX,
                )
            )

    def pan(self, x, y, h):
        if self.mode == "Sky":
            self.turn(x, y, 1)
        else:
            self.cancel()
            self.pos += (self.up * y - self.right * x) * self.dist / self.focal(h)
            self.mode = "Free"

    def move(self, x, y, z, dt, fast):
        if self.mode == "Sky":
            self.turn(-x * dt * 235, (z + y) * dt * 235, 1)
            return
        self.cancel()
        self.mode = "Free"
        v = x * self.right + y * self.forward + z * self.up
        self.pos += v / max(1, np.linalg.norm(v)) * self.speed * dt * (3 if fast else 1)

    def focal(self, h):
        return h * 0.5 / math.tan(math.radians(self.fov * 0.5))

    def update(self, dt):
        if self.flight:
            self.flight[0] += dt
            t, d, a, b = self.flight
            u = min(1.0, t / d)
            u = u**3 * (10 + u * (-15 + 6 * u))
            self.boost = 16 * u * u * (1 - u) ** 2 if d >= 2 else 0
            # Travel via a high point. Distances vary logarithmically to preserve
            # fine control near stars even after crossing intergalactic space.
            span = np.linalg.norm(b[0] - a[0])
            peak = max(a[1], b[1], min(MAX, span * 0.68))
            climb = math.log(peak / a[1])
            descent = math.log(peak / b[1])
            split = (climb + 1.0) / (climb + descent + 2.0)
            # Round off the crest of the zoom curve without a stop in translation.
            left = u < split
            v = u / split if left else (1 - u) / (1 - split)
            v = min(1.0, max(0.0, v))
            eased = v + v * v - v**3
            self.dist = (a[1] if left else b[1]) * math.exp(
                (climb if left else descent) * eased
            )
            # Match the pivot velocity on both sides of the crest.
            leg = split if left else 1 - split
            weight = 0.5 * v * v * (1 + (2 - 2 * leg) * (1 - v)) * self.dist / peak
            self.pos = (
                a[0] + (b[0] - a[0]) * weight if left else b[0] + (a[0] - b[0]) * weight
            )
            self.yaw, self.pitch, self.fov = [
                a[i] + (b[i] - a[i]) * u for i in (2, 3, 5)
            ]
            self.fov += 3 * self.boost
            if t >= d:
                self.goal = b[1]
                self.flight = None
        else:
            self.boost *= math.exp(-8 * dt)
            if self.mode != "Sky":
                self.fov += (50 - self.fov) * (1 - math.exp(-6 * dt))
            self.goal = max(self.floor, self.goal)
            self.dist = max(
                self.floor,
                math.exp(
                    math.log(self.goal)
                    + (math.log(self.dist) - math.log(self.goal)) * math.exp(-12 * dt)
                ),
            )
        self.speed = min(85e9, self.dist * 0.56)
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        h, v = math.cos(self.pitch), math.sin(self.pitch)
        self.basis = np.array([[c, s, 0], [-s * v, c * v, h], [-s * h, c * h, -v]])
        if self.mode == "Sky":
            self.basis = self.basis @ EQ.T
        self.right, self.up, self.forward = self.basis
        if self.aim_eye is not None:
            if self.flight:
                self.pos = self.aim_eye + self.forward * self.dist
            else:
                self.aim_eye = None
        if self.free_eye is not None and self.mode == "Free":
            self.pos = self.free_eye + self.forward * self.dist
        self.free_eye = None
        self.eye = (
            self.pos.copy()
            if self.mode == "Sky"
            else self.pos - self.forward * self.dist
        )

    def project(self, xyz, size):
        p = (np.asarray(xyz) - self.eye) @ self.basis.T
        xy = (
            p[..., :2]
            * [1.0, -1.0]
            * self.focal(size[1])
            / np.maximum(p[..., 2:], 1.0e-15)
        )
        return xy + np.array([size[0] * 0.5, size[1] * (0.5 - 0.5 * self.shift)]), p[
            ..., 2
        ]
