"""Base class every element (fire/water/air/earth) inherits from."""

import math

from particles import ParticleSystem


class ElementEffect:
    name = "base"

    def __init__(self):
        self.particles = ParticleSystem()
        self.intensity = 1.0  # scales with hand speed

    def update(self, dt):
        self.particles.update(dt)

    def draw(self, frame):
        self.particles.draw(frame)

    def clear(self):
        self.particles.clear()

    def spawn_aura(self, hand_state, dt):
        """Continuously emit particles around a present hand. Override."""
        raise NotImplementedError

    def spawn_attack(self, gesture, hand_state, other_hand=None):
        """Emit a burst of particles for a recognized single-hand attack. Override."""
        raise NotImplementedError

    def spawn_combo_attack(self, left, right):
        """Emit particles for a two-hand combined attack. Override."""
        raise NotImplementedError

    def spawn_fist_jet(self, hand_state, dt):
        """
        Continuous directional stream while a fist is held forward, e.g. the
        sustained flame jet from a firebender's punch. No-op by default;
        only fire overrides this.
        """
        pass

    def spawn_camera_blast(self, left, right):
        """
        Big radial burst triggered when both hands are thrust toward the
        camera (see gestures.TwoHandGestures.hands_approaching_camera).
        Override.
        """
        raise NotImplementedError

    def set_intensity_from_speed(self, hand_state, max_speed=1600):
        speed = math.hypot(*hand_state.velocity) if hand_state.present else 0
        self.intensity = 0.6 + 1.4 * min(1.0, speed / max_speed)
