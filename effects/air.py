import math
import random

from effects.base import ElementEffect
from particles import Particle

AIR_COLORS = [(230, 230, 230), (200, 255, 220), (220, 245, 245)]


class AirEffect(ElementEffect):
    name = "air"

    def __init__(self):
        super().__init__()
        # Soft additive glow, lighter blur than fire so it stays translucent
        # and airy instead of looking like smoke.
        self.particles.render_mode = "glow"
        self.particles.blur_size = 13

    def spawn_aura(self, hand_state, dt):
        if not hand_state.present:
            return
        self.set_intensity_from_speed(hand_state)
        cx, cy = hand_state.palm_center
        count = int(5 * self.intensity)
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(15, 35)
            x, y = cx + math.cos(angle) * r, cy + math.sin(angle) * r
            speed = random.uniform(40, 90)
            vx, vy = -math.sin(angle) * speed, math.cos(angle) * speed
            self.particles.emit(Particle(
                x, y, vx, vy, life=random.uniform(0.4, 0.7),
                size=random.uniform(3, 7), color=random.choice(AIR_COLORS),
                gravity=0, spin=random.uniform(-180, 180), shape="ring"))

    def spawn_attack(self, gesture, hand_state, other_hand=None):
        cx, cy = hand_state.palm_center
        vx, vy = hand_state.velocity
        speed = math.hypot(vx, vy)
        dir_x = vx / speed if speed else 1
        dir_y = vy / speed if speed else 0

        if gesture == "circle":
            self._tornado(cx, cy)
        elif gesture == "push":
            self._air_blast(cx, cy, dir_x, dir_y)
        elif gesture == "fast":
            self._gust(cx, cy, dir_x, dir_y)

    def spawn_combo_attack(self, left, right):
        cx = (left.palm_center[0] + right.palm_center[0]) / 2
        cy = (left.palm_center[1] + right.palm_center[1]) / 2
        radius = max(80, math.hypot(left.palm_center[0] - right.palm_center[0],
                                     left.palm_center[1] - right.palm_center[1]) / 2)
        for _ in range(90):
            angle = random.uniform(0, 2 * math.pi)
            x, y = cx + math.cos(angle) * radius, cy + math.sin(angle) * radius
            speed = random.uniform(50, 120)
            vx, vy = -math.sin(angle) * speed, math.cos(angle) * speed
            self.particles.emit(Particle(
                x, y, vx, vy, life=0.6, size=random.uniform(4, 9),
                color=random.choice(AIR_COLORS), gravity=0, shape="ring"))

    def spawn_camera_blast(self, left, right):
        """Twin curling wind spirals bursting straight at the camera."""
        cx = (left.palm_center[0] + right.palm_center[0]) / 2
        cy = (left.palm_center[1] + right.palm_center[1]) / 2
        for i in range(140):
            t = i / 140
            spiral_angle = t * math.pi * 6
            radius = 10 + t * 90
            base_speed = 350 + t * 550
            # curling ribbon: outward radial motion + tangential swirl combined
            rx = math.cos(spiral_angle) * radius
            ry = math.sin(spiral_angle) * radius
            vx = math.cos(spiral_angle) * base_speed - math.sin(spiral_angle) * 200
            vy = math.sin(spiral_angle) * base_speed + math.cos(spiral_angle) * 200
            self.particles.emit(Particle(
                cx + rx, cy + ry, vx, vy, life=random.uniform(0.4, 0.8),
                size=random.uniform(3, 8), color=random.choice(AIR_COLORS),
                gravity=0, spin=random.uniform(-220, 220), shape="ring"))

    def _tornado(self, x, y):
        for _ in range(80):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(10, 100)
            speed = random.uniform(200, 450)
            vx, vy = -math.sin(angle) * speed, math.cos(angle) * speed - 120
            self.particles.emit(Particle(
                x + math.cos(angle) * r, y + math.sin(angle) * r, vx, vy,
                life=random.uniform(0.5, 0.9), size=random.uniform(3, 8),
                color=random.choice(AIR_COLORS), gravity=-20, shape="ring"))

    def _air_blast(self, x, y, dx, dy):
        """Curling spiral wisps peeling off a forward push — like the
        reference art's twin curved wind ribbons rather than a straight cone."""
        perp_x, perp_y = -dy, dx
        for i in range(55):
            t = i / 55
            spread = random.uniform(-0.3, 0.3)
            s = random.uniform(500, 950)
            curl = math.sin(t * math.pi * 4) * 220 * (1 - t * 0.4)
            vx = (dx * math.cos(spread) - dy * math.sin(spread)) * s + perp_x * curl
            vy = (dx * math.sin(spread) + dy * math.cos(spread)) * s + perp_y * curl
            self.particles.emit(Particle(
                x, y, vx, vy, life=random.uniform(0.3, 0.55),
                size=random.uniform(3, 7), color=random.choice(AIR_COLORS),
                gravity=0, spin=random.uniform(-200, 200), shape="ring"))

    def _gust(self, x, y, dx, dy):
        for _ in range(35):
            s = random.uniform(300, 600)
            vx, vy = dx * s + random.uniform(-60, 60), dy * s + random.uniform(-60, 60)
            self.particles.emit(Particle(
                x, y, vx, vy, life=0.4, size=random.uniform(2, 5),
                color=random.choice(AIR_COLORS), gravity=0, shape="circle"))
