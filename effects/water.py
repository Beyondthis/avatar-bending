import math
import random

from effects.base import ElementEffect
from particles import Particle

WATER_COLORS = [(255, 180, 60), (255, 150, 30), (255, 200, 100), (255, 220, 150)]


class WaterEffect(ElementEffect):
    name = "water"

    def __init__(self):
        super().__init__()
        # Streaked flow render: elongated motion trails + specular glints,
        # closer to how flowing water actually reads on camera than flat dots.
        self.particles.render_mode = "flow"

    def spawn_aura(self, hand_state, dt):
        if not hand_state.present:
            return
        self.set_intensity_from_speed(hand_state)
        cx, cy = hand_state.palm_center
        count = int(5 * self.intensity)
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(5, 22)
            x, y = cx + math.cos(angle) * r, cy + math.sin(angle) * r
            vx, vy = math.cos(angle) * 20, math.sin(angle) * 20 + 30
            self.particles.emit(Particle(
                x, y, vx, vy, life=random.uniform(0.4, 0.8),
                size=random.uniform(4, 10), color=random.choice(WATER_COLORS),
                gravity=90, shape="circle", hue_flicker=random.random()))

    def spawn_attack(self, gesture, hand_state, other_hand=None):
        cx, cy = hand_state.palm_center
        vx, vy = hand_state.velocity
        speed = math.hypot(vx, vy)
        dir_x = vx / speed if speed else 1
        dir_y = vy / speed if speed else 0

        if gesture == "swipe":
            self._water_wave(cx, cy, dir_x, dir_y)
        elif gesture == "pull":
            self._water_whip(cx, cy, dir_x, dir_y)
        elif gesture == "circle":
            self._water_vortex(cx, cy)

    def spawn_combo_attack(self, left, right):
        cx = (left.palm_center[0] + right.palm_center[0]) / 2
        cy = (left.palm_center[1] + right.palm_center[1]) / 2
        radius = max(60, math.hypot(left.palm_center[0] - right.palm_center[0],
                                     left.palm_center[1] - right.palm_center[1]) / 2)
        for _ in range(90):
            angle = random.uniform(0, 2 * math.pi)
            x, y = cx + math.cos(angle) * radius, cy + math.sin(angle) * radius
            vx, vy = math.cos(angle) * 40, math.sin(angle) * 40
            self.particles.emit(Particle(
                x, y, vx, vy, life=0.6, size=random.uniform(5, 11),
                color=random.choice(WATER_COLORS), gravity=20, shape="ring"))

    def spawn_camera_blast(self, left, right):
        """Big radial splash — like a wave crashing straight at the camera."""
        cx = (left.palm_center[0] + right.palm_center[0]) / 2
        cy = (left.palm_center[1] + right.palm_center[1]) / 2
        for _ in range(150):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(250, 800)
            vx, vy = math.cos(angle) * speed, math.sin(angle) * speed
            self.particles.emit(Particle(
                cx, cy, vx, vy, life=random.uniform(0.4, 0.9),
                size=random.uniform(6, 15), color=random.choice(WATER_COLORS),
                gravity=180, shape="circle", hue_flicker=random.random()))

    def _water_wave(self, x, y, dx, dy):
        for _ in range(60):
            spread = random.uniform(-0.5, 0.5)
            s = random.uniform(350, 700)
            vx = (dx * math.cos(spread) - dy * math.sin(spread)) * s
            vy = (dx * math.sin(spread) + dy * math.cos(spread)) * s
            self.particles.emit(Particle(
                x, y, vx, vy, life=random.uniform(0.45, 0.8),
                size=random.uniform(5, 11), color=random.choice(WATER_COLORS),
                gravity=140, shape="circle", hue_flicker=random.random()))

    def _water_whip(self, x, y, dx, dy):
        for i in range(40):
            t = i / 40
            vx, vy = dx * (500 - t * 300), dy * (500 - t * 300)
            self.particles.emit(Particle(
                x, y, vx, vy, life=0.35, size=random.uniform(4, 8),
                color=random.choice(WATER_COLORS), gravity=60, shape="circle"))

    def _water_vortex(self, x, y):
        for _ in range(70):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(10, 80)
            speed = random.uniform(150, 320)
            vx, vy = -math.sin(angle) * speed, math.cos(angle) * speed
            self.particles.emit(Particle(
                x + math.cos(angle) * r, y + math.sin(angle) * r, vx, vy,
                life=random.uniform(0.5, 0.85), size=random.uniform(5, 11),
                color=random.choice(WATER_COLORS), gravity=40, shape="circle"))
