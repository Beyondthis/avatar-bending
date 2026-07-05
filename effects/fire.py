import math
import random

from effects.base import ElementEffect
from particles import Particle

FIRE_COLORS = [(0, 80, 255), (0, 140, 255), (0, 200, 255), (30, 230, 255)]


class FireEffect(ElementEffect):
    name = "fire"

    def __init__(self):
        super().__init__()
        # Additive glow render: bright, blurred halo + crisp core, like a
        # real flame instead of a flat colored blob.
        self.particles.render_mode = "glow"
        self.particles.blur_size = 17

    def spawn_aura(self, hand_state, dt):
        if not hand_state.present:
            return
        self.set_intensity_from_speed(hand_state)
        cx, cy = hand_state.palm_center
        count = int(6 * self.intensity)
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(0, 18)
            x, y = cx + math.cos(angle) * r, cy + math.sin(angle) * r
            vx = random.uniform(-25, 25)
            vy = random.uniform(-140, -60) * self.intensity
            self.particles.emit(Particle(
                x, y, vx, vy, life=random.uniform(0.35, 0.7),
                size=random.uniform(6, 14), color=random.choice(FIRE_COLORS),
                gravity=-40, spin=random.uniform(-90, 90), shape="circle",
                hue_flicker=random.random()))
        if random.random() < 0.3:
            self.particles.emit(Particle(
                cx, cy, random.uniform(-60, 60), random.uniform(-200, -100),
                life=0.4, size=3, color=(0, 255, 255), gravity=100, shape="spark"))

    def spawn_fist_jet(self, hand_state, dt):
        """
        Sustained flame stream shooting out along the forearm direction
        while the hand is held as a fist and forward — matches a firebender
        holding a punch, not just the instant of the punch itself.
        """
        if not (hand_state.present and hand_state.is_fist()):
            return
        cx, cy = hand_state.palm_center
        angle = math.radians(hand_state.rotation)
        dx, dy = math.cos(angle), math.sin(angle)
        for _ in range(9):
            spread = random.uniform(-0.16, 0.16)
            speed = random.uniform(450, 800)
            vx = (dx * math.cos(spread) - dy * math.sin(spread)) * speed
            vy = (dx * math.sin(spread) + dy * math.cos(spread)) * speed
            jitter = random.uniform(-8, 8)
            self.particles.emit(Particle(
                cx + dx * 10 + jitter, cy + dy * 10 + jitter, vx, vy,
                life=random.uniform(0.25, 0.4), size=random.uniform(10, 18),
                color=random.choice(FIRE_COLORS), gravity=-15, shape="circle",
                hue_flicker=random.random()))

    def spawn_attack(self, gesture, hand_state, other_hand=None):
        cx, cy = hand_state.palm_center
        vx, vy = hand_state.velocity
        speed = math.hypot(vx, vy)
        dir_x = vx / speed if speed else 0
        dir_y = vy / speed if speed else -1

        if gesture == "punch":
            self._fireball(cx, cy, dir_x, dir_y, speed)
        elif gesture in ("swipe", "fast"):
            self._flame_wave(cx, cy, dir_x, dir_y)
        elif gesture == "circle":
            self._fire_vortex(cx, cy)

    def spawn_combo_attack(self, left, right):
        cx = (left.palm_center[0] + right.palm_center[0]) / 2
        cy = (left.palm_center[1] + right.palm_center[1]) / 2
        for _ in range(120):
            angle = random.uniform(-0.4, 0.4) - math.pi / 2
            speed = random.uniform(400, 900)
            vx, vy = math.cos(angle) * speed, math.sin(angle) * speed
            self.particles.emit(Particle(
                cx, cy, vx, vy, life=random.uniform(0.5, 1.0),
                size=random.uniform(10, 22), color=random.choice(FIRE_COLORS),
                gravity=-30, shape="circle"))

    def spawn_camera_blast(self, left, right):
        """Big radial fireball explosion — both hands thrust toward camera."""
        cx = (left.palm_center[0] + right.palm_center[0]) / 2
        cy = (left.palm_center[1] + right.palm_center[1]) / 2
        for _ in range(160):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(300, 950)
            vx, vy = math.cos(angle) * speed, math.sin(angle) * speed
            self.particles.emit(Particle(
                cx, cy, vx, vy, life=random.uniform(0.4, 0.9),
                size=random.uniform(10, 24), color=random.choice(FIRE_COLORS),
                gravity=-20, shape="circle", hue_flicker=random.random()))

    def _fireball(self, x, y, dx, dy, speed):
        for _ in range(35):
            spread = random.uniform(-0.25, 0.25)
            s = random.uniform(600, 1100) + speed * 0.3
            vx = (dx * math.cos(spread) - dy * math.sin(spread)) * s
            vy = (dx * math.sin(spread) + dy * math.cos(spread)) * s
            self.particles.emit(Particle(
                x, y, vx, vy, life=random.uniform(0.35, 0.6),
                size=random.uniform(8, 16), color=random.choice(FIRE_COLORS),
                gravity=-10, shape="circle"))

    def _flame_wave(self, x, y, dx, dy):
        for _ in range(50):
            spread = random.uniform(-0.6, 0.6)
            s = random.uniform(400, 900)
            vx = (dx * math.cos(spread) - dy * math.sin(spread)) * s
            vy = (dx * math.sin(spread) + dy * math.cos(spread)) * s
            self.particles.emit(Particle(
                x, y, vx, vy, life=random.uniform(0.3, 0.55),
                size=random.uniform(6, 13), color=random.choice(FIRE_COLORS),
                gravity=20, shape="circle"))

    def _fire_vortex(self, x, y):
        for _ in range(70):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(10, 90)
            speed = random.uniform(150, 350)
            vx, vy = -math.sin(angle) * speed, math.cos(angle) * speed - 60
            self.particles.emit(Particle(
                x + math.cos(angle) * r, y + math.sin(angle) * r, vx, vy,
                life=random.uniform(0.5, 0.9), size=random.uniform(7, 15),
                color=random.choice(FIRE_COLORS), gravity=-30, shape="circle"))
