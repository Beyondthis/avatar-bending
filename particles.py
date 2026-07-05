"""
Reusable particle engine shared by every element (fire/water/air/earth).

Three render modes, chosen per-element to look closer to real material:
  - "glow": additive bloom with a blurred halo + crisp core (fire, air)
  - "flow": streaked alpha blend with specular highlights (water)
  - "solid": shaded rock polygons / dust, no blur (earth)

Everything is composited directly onto the OpenCV BGR frame each frame.
"""

import math
import random

import cv2
import numpy as np


class Particle:
    __slots__ = (
        "x", "y", "prev_x", "prev_y", "vx", "vy", "life", "max_life", "size",
        "start_size", "end_size", "rotation", "spin", "opacity", "color",
        "gravity", "wind", "shape", "hue_flicker", "poly_offsets",
    )

    def __init__(self, x, y, vx, vy, life, size, color, gravity=0.0,
                 wind=0.0, spin=0.0, end_size=None, shape="circle",
                 hue_flicker=0.0):
        self.x = x
        self.y = y
        self.prev_x = x
        self.prev_y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.start_size = size
        self.end_size = end_size if end_size is not None else size * 0.15
        self.size = size
        self.rotation = random.uniform(0, 360)
        self.spin = spin
        self.opacity = 1.0
        self.color = color  # BGR tuple
        self.gravity = gravity
        self.wind = wind
        self.shape = shape
        self.hue_flicker = hue_flicker
        # Stable per-particle rock silhouette (only used for shape=="rock"),
        # computed once so it doesn't visibly reshape/flicker every frame.
        if shape == "rock":
            self.poly_offsets = [
                (random.uniform(0.7, 1.15), random.uniform(-0.3, 0.3))
                for _ in range(6)
            ]
        else:
            self.poly_offsets = None

    @property
    def alive(self):
        return self.life > 0

    def update(self, dt):
        self.life -= dt
        if self.life <= 0:
            return
        self.prev_x, self.prev_y = self.x, self.y
        t = 1.0 - (self.life / self.max_life)
        self.vy += self.gravity * dt
        self.vx += self.wind * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rotation += self.spin * dt
        self.size = self.start_size + (self.end_size - self.start_size) * t
        self.opacity = max(0.0, 1.0 - t)


class ParticleSystem:
    """Reusable particle engine. Each element configures/emits into one of these."""

    def __init__(self, max_particles=1500, render_mode="solid", blur_size=15):
        self.particles = []
        self.max_particles = max_particles
        self.render_mode = render_mode
        self.blur_size = blur_size if blur_size % 2 == 1 else blur_size + 1

    def emit(self, particle: Particle):
        if len(self.particles) < self.max_particles:
            self.particles.append(particle)

    def update(self, dt):
        alive = []
        for p in self.particles:
            p.update(dt)
            if p.alive:
                alive.append(p)
        self.particles = alive

    def clear(self):
        self.particles = []

    def draw(self, frame):
        if not self.particles:
            return frame
        if self.render_mode == "glow":
            self._draw_glow(frame)
        elif self.render_mode == "flow":
            self._draw_flow(frame)
        else:
            self._draw_solid(frame)
        return frame

    # ---------------- glow: fire / air ----------------
    def _draw_glow(self, frame):
        h, w = frame.shape[:2]
        glow = np.zeros((h, w, 3), dtype=np.float32)

        for p in self.particles:
            if p.opacity <= 0 or p.size <= 0:
                continue
            x, y = int(p.x), int(p.y)
            if x < -60 or x > w + 60 or y < -60 or y > h + 60:
                continue
            size = max(1, int(p.size))
            color = [c * p.opacity for c in p.color]
            cv2.circle(glow, (x, y), size, color, -1, lineType=cv2.LINE_AA)
            if p.shape != "spark":
                px, py = int(p.prev_x), int(p.prev_y)
                if (px, py) != (x, y):
                    cv2.line(glow, (px, py), (x, y), color,
                             max(1, size // 2), lineType=cv2.LINE_AA)

        glow = cv2.GaussianBlur(glow, (self.blur_size, self.blur_size), 0)

        frame_f = frame.astype(np.float32)
        result = 255.0 - (255.0 - frame_f) * (255.0 - np.clip(glow, 0, 255)) / 255.0
        np.clip(result, 0, 255, out=result)
        frame[:] = result.astype(np.uint8)

        # crisp bright cores on top so shapes stay readable through the bloom
        for p in self.particles:
            if p.opacity <= 0.15 or p.size <= 0:
                continue
            x, y = int(p.x), int(p.y)
            if x < -20 or x > w + 20 or y < -20 or y > h + 20:
                continue
            core_size = max(1, int(p.size * 0.4))
            core_color = tuple(min(255, int(c * 1.3)) for c in p.color)
            alpha = float(np.clip(p.opacity, 0, 1))
            pad = core_size + 3
            x0, x1 = max(0, x - pad), min(w, x + pad)
            y0, y1 = max(0, y - pad), min(h, y + pad)
            if x1 <= x0 or y1 <= y0:
                continue
            region = frame[y0:y1, x0:x1]
            patch = region.copy()
            cv2.circle(patch, (x - x0, y - y0), core_size, core_color, -1, cv2.LINE_AA)
            cv2.addWeighted(patch, alpha, region, 1 - alpha, 0, dst=region)

    # ---------------- flow: water ----------------
    def _draw_flow(self, frame):
        h, w = frame.shape[:2]
        for p in self.particles:
            if p.opacity <= 0 or p.size <= 0:
                continue
            x, y = int(p.x), int(p.y)
            if x < -50 or x > w + 50 or y < -50 or y > h + 50:
                continue
            size = max(1, int(p.size))
            color = tuple(int(c) for c in p.color)
            alpha = float(np.clip(p.opacity, 0, 1))

            pad = size + 6
            x0, x1 = max(0, x - pad), min(w, x + pad)
            y0, y1 = max(0, y - pad), min(h, y + pad)
            if x1 <= x0 or y1 <= y0:
                continue
            region = frame[y0:y1, x0:x1]
            patch = region.copy()
            cx, cy = x - x0, y - y0
            px, py = int(p.prev_x) - x0, int(p.prev_y) - y0

            cv2.line(patch, (px, py), (cx, cy), color, max(1, size), cv2.LINE_AA)
            cv2.circle(patch, (cx, cy), size, color, -1, cv2.LINE_AA)
            if p.hue_flicker > 0.7:
                hl = tuple(min(255, c + 80) for c in color)
                cv2.circle(patch, (cx - size // 3, cy - size // 3),
                           max(1, size // 4), hl, -1, cv2.LINE_AA)

            blurred = cv2.GaussianBlur(patch, (3, 3), 0)
            cv2.addWeighted(blurred, alpha, region, 1 - alpha, 0, dst=region)

    # ---------------- solid: earth ----------------
    def _draw_solid(self, frame):
        h, w = frame.shape[:2]
        for p in self.particles:
            if p.opacity <= 0 or p.size <= 0:
                continue
            x, y = int(p.x), int(p.y)
            if x < -50 or x > w + 50 or y < -50 or y > h + 50:
                continue
            size = max(1, int(p.size))
            color = tuple(int(c) for c in p.color)
            alpha = float(np.clip(p.opacity, 0, 1))

            pad = size + 4
            x0, x1 = max(0, x - pad), min(w, x + pad)
            y0, y1 = max(0, y - pad), min(h, y + pad)
            if x1 <= x0 or y1 <= y0:
                continue
            region = frame[y0:y1, x0:x1]
            patch = region.copy()
            cx, cy = x - x0, y - y0

            if p.shape == "rock" and p.poly_offsets:
                self._draw_rock(patch, cx, cy, size, p.rotation, color, p.poly_offsets)
            elif p.shape == "circle":
                cv2.circle(patch, (cx, cy), size, color, -1, cv2.LINE_AA)
            else:
                cv2.rectangle(patch, (cx - size, cy - size), (cx + size, cy + size),
                              color, -1, cv2.LINE_AA)

            cv2.addWeighted(patch, alpha, region, 1 - alpha, 0, dst=region)

    @staticmethod
    def _draw_rock(patch, cx, cy, size, rotation_deg, color, poly_offsets):
        n = len(poly_offsets)
        pts = []
        for i, (rmul, aoff) in enumerate(poly_offsets):
            ang = math.radians(rotation_deg) + i * (2 * math.pi / n) + aoff
            r = size * rmul
            pts.append((int(cx + math.cos(ang) * r), int(cy + math.sin(ang) * r)))
        pts = np.array(pts, dtype=np.int32)
        cv2.fillPoly(patch, [pts], color, lineType=cv2.LINE_AA)
        light = tuple(min(255, int(c * 1.3)) for c in color)
        dark = tuple(int(c * 0.55) for c in color)
        cv2.polylines(patch, [pts], True, dark, 1, cv2.LINE_AA)
        cv2.circle(patch, (cx - size // 3, cy - size // 3), max(1, size // 4),
                   light, -1, cv2.LINE_AA)
