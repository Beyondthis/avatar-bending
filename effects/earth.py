import math
import random

from effects.base import ElementEffect
from particles import Particle

EARTH_COLORS = [(30, 70, 100), (45, 90, 120), (60, 110, 140), (20, 50, 70)]


class EarthEffect(ElementEffect):
    name = "earth"

    def spawn_aura(self, hand_state, dt):
        if not hand_state.present:
            return
        self.set_intensity_from_speed(hand_state)
        cx, cy = hand_state.palm_center
        count = int(4 * self.intensity)
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(15, 40)
            x, y = cx + math.cos(angle) * r, cy + math.sin(angle) * r
            self.particles.emit(Particle(
                x, y, random.uniform(-15, 15), random.uniform(-15, 15),
                life=random.uniform(0.6, 1.1), size=random.uniform(4, 9),
                color=random.choice(EARTH_COLORS), gravity=15,
                spin=random.uniform(-60, 60), shape="rock"))

    def spawn_attack(self, gesture, hand_state, other_hand=None):
        cx, cy = hand_state.palm_center
        vy = hand_state.velocity[1]

        if gesture == "punch":
            self._rock_projectile(cx, cy, hand_state.velocity)
        elif vy < -400:
            self._rock_pillar(cx, cy)
        elif vy > 400:
            self._ground_slam(cx, cy)

    def spawn_combo_attack(self, left, right):
        cx = (left.palm_center[0] + right.palm_center[0]) / 2
        cy = (left.palm_center[1] + right.palm_center[1]) / 2
        for _ in range(70):
            offset_x = random.uniform(-90, 90)
            self.particles.emit(Particle(
                cx + offset_x, cy + random.uniform(-20, 20),
                random.uniform(-10, 10), random.uniform(-260, -120),
                life=random.uniform(0.6, 1.0), size=random.uniform(6, 14),
                color=random.choice(EARTH_COLORS), gravity=260,
                spin=random.uniform(-120, 120), shape="rock"))

    def spawn_camera_blast(self, left, right):
        """Shockwave of jagged rock shards thrown straight at the camera."""
        cx = (left.palm_center[0] + right.palm_center[0]) / 2
        cy = (left.palm_center[1] + right.palm_center[1]) / 2
        for _ in range(90):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(400, 950)
            vx, vy = math.cos(angle) * speed, math.sin(angle) * speed
            self.particles.emit(Particle(
                cx, cy, vx, vy, life=random.uniform(0.35, 0.7),
                size=random.uniform(8, 18), color=random.choice(EARTH_COLORS),
                gravity=250, spin=random.uniform(-260, 260), shape="rock"))

    def _rock_projectile(self, x, y, velocity):
        vx, vy = velocity
        speed = math.hypot(vx, vy) or 1
        dx, dy = vx / speed, vy / speed
        for _ in range(25):
            s = random.uniform(500, 900)
            self.particles.emit(Particle(
                x, y, dx * s + random.uniform(-40, 40), dy * s + random.uniform(-40, 40),
                life=random.uniform(0.4, 0.7), size=random.uniform(7, 15),
                color=random.choice(EARTH_COLORS), gravity=200,
                spin=random.uniform(-180, 180), shape="rock"))

    def _rock_pillar(self, x, y):
        for _ in range(60):
            self.particles.emit(Particle(
                x + random.uniform(-30, 30), y,
                random.uniform(-30, 30), random.uniform(-500, -250),
                life=random.uniform(0.5, 0.9), size=random.uniform(8, 16),
                color=random.choice(EARTH_COLORS), gravity=350,
                spin=random.uniform(-90, 90), shape="rock"))

    def _ground_slam(self, x, y):
        for _ in range(60):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(150, 400)
            self.particles.emit(Particle(
                x, y, math.cos(angle) * speed, abs(math.sin(angle) * speed) * -0.3 + 40,
                life=random.uniform(0.4, 0.8), size=random.uniform(4, 10),
                color=random.choice(EARTH_COLORS), gravity=280,
                spin=random.uniform(-90, 90), shape="rock"))
