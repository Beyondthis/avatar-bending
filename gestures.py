"""
Classifies raw hand-position history into discrete gestures:
swipe, punch, push, pull, circle, fast, slow.
"""

import math
from collections import deque

from utils.geometry import distance


class GestureType:
    NONE = "none"
    SWIPE = "swipe"
    PUNCH = "punch"
    PUSH = "push"
    PULL = "pull"
    CIRCLE = "circle"
    FAST = "fast"
    SLOW = "slow"


class GestureRecognizer:
    """
    Keeps a short rolling history of one hand's position/velocity and
    classifies the most recent motion into a GestureType.
    """

    def __init__(self, history_len=8, fast_thresh=900, slow_thresh=120,
                 circle_min_points=10):
        self.history_len = history_len
        self.fast_thresh = fast_thresh   # px/sec
        self.slow_thresh = slow_thresh
        self.circle_min_points = circle_min_points
        self.history = deque(maxlen=history_len)  # (x, y, vx, vy, is_fist, t)

    def update(self, hand_state, now):
        if not hand_state.present:
            return GestureType.NONE
        x, y = hand_state.palm_center
        vx, vy = hand_state.velocity
        self.history.append((x, y, vx, vy, hand_state.is_fist(), now))
        return self._classify()

    def _classify(self):
        if len(self.history) < 4:
            return GestureType.NONE

        speeds = [math.hypot(vx, vy) for _, _, vx, vy, _, _ in self.history]
        avg_speed = sum(speeds) / len(speeds)
        peak_speed = max(speeds)
        is_fist_now = self.history[-1][4]

        if self._is_circle():
            return GestureType.CIRCLE

        first, last = self.history[0], self.history[-1]
        dx, dy = last[0] - first[0], last[1] - first[1]
        dist = math.hypot(dx, dy)

        if peak_speed > self.fast_thresh and dist > 60:
            if abs(dx) > abs(dy) * 1.4:
                return GestureType.SWIPE
            # Hand shape decides punch (closed fist, like a firebender's
            # strike) vs. push (open palm, like an airbender's shove) —
            # direction alone can't tell these apart on a 2D camera.
            return GestureType.PUNCH if is_fist_now else GestureType.PUSH
        if peak_speed > self.fast_thresh:
            return GestureType.FAST

        if dy > 20 and self.slow_thresh < avg_speed < self.fast_thresh:
            return GestureType.PULL

        if avg_speed < self.slow_thresh:
            return GestureType.SLOW

        return GestureType.NONE

    def _is_circle(self):
        if len(self.history) < self.circle_min_points:
            return False
        pts = [(p[0], p[1]) for p in self.history]
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        radii = [distance(p, (cx, cy)) for p in pts]
        avg_r = sum(radii) / len(radii)
        if avg_r < 20:
            return False
        radius_var = sum(abs(r - avg_r) for r in radii) / len(radii)
        if radius_var > avg_r * 0.55:
            return False

        angles = [math.atan2(p[1] - cy, p[0] - cx) for p in pts]
        total_delta = 0.0
        for i in range(1, len(angles)):
            d = angles[i] - angles[i - 1]
            while d > math.pi:
                d -= 2 * math.pi
            while d < -math.pi:
                d += 2 * math.pi
            total_delta += d
        return abs(total_delta) > math.radians(220)

    def reset(self):
        self.history.clear()


class TwoHandGestures:
    """Detects combined two-hand gestures (together / spread / both-forward / both-up)."""

    def __init__(self, together_thresh=110, spread_thresh=380):
        self.together_thresh = together_thresh
        self.spread_thresh = spread_thresh

    def hands_together(self, left, right):
        if not (left.present and right.present):
            return False
        return distance(left.palm_center, right.palm_center) < self.together_thresh

    def hands_spread(self, left, right):
        if not (left.present and right.present):
            return False
        return distance(left.palm_center, right.palm_center) > self.spread_thresh

    def both_moving_up(self, left, right, thresh=-150):
        if not (left.present and right.present):
            return False
        return left.velocity[1] < thresh and right.velocity[1] < thresh

    def both_moving_down(self, left, right, thresh=150):
        if not (left.present and right.present):
            return False
        return left.velocity[1] > thresh and right.velocity[1] > thresh

    def both_forward_fast(self, left, right, thresh=700):
        if not (left.present and right.present):
            return False
        ls = math.hypot(*left.velocity)
        rs = math.hypot(*right.velocity)
        return ls > thresh and rs > thresh

    def hands_approaching_camera(self, left, right, thresh=50):
        """
        True when both hands' apparent size is growing quickly — the
        depth-proxy signal for "pushing both hands out toward the camera",
        e.g. Aang's two-handed air blast pose. A single webcam can't see
        depth directly, so this uses hand-scale growth as the stand-in.
        Threshold lowered to 50 px/sec (realistic hand approach speed).
        """
        if not (left.present and right.present):
            return False
        # Require at least 3 frames of tracking for stable velocity calculation
        if left._frames_since_present < 3 or right._frames_since_present < 3:
            return False
        return left.scale_velocity > thresh and right.scale_velocity > thresh
