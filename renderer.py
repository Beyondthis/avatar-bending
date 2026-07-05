"""Draws hand skeletons and the on-screen HUD onto the frame."""

import cv2

ELEMENT_COLORS = {
    "fire": (0, 100, 255),
    "water": (255, 150, 30),
    "air": (230, 230, 230),
    "earth": (40, 90, 120),
    None: (200, 200, 200),
}

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]


class Renderer:
    def draw_hand_skeleton(self, frame, hand_state):
        if not hand_state.present or not hand_state.landmarks:
            return
        pts = hand_state.landmarks
        for a, b in HAND_CONNECTIONS:
            cv2.line(frame, pts[a], pts[b], (80, 80, 80), 1, cv2.LINE_AA)
        for x, y in pts:
            cv2.circle(frame, (x, y), 2, (150, 150, 150), -1, cv2.LINE_AA)

    def draw_hud(self, frame, active_element, voice_status, fps):
        h, w = frame.shape[:2]
        color = ELEMENT_COLORS.get(active_element, ELEMENT_COLORS[None])
        label = active_element.upper() if active_element else "IDLE"

        cv2.rectangle(frame, (0, 0), (w, 46), (20, 20, 20), -1)
        cv2.putText(frame, f"Element: {label}", (14, 32),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2, cv2.LINE_AA)
        cv2.putText(frame, f"FPS: {fps:.0f}", (w - 130, 32),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2, cv2.LINE_AA)

        if voice_status:
            cv2.putText(frame, f"heard: '{voice_status}'", (14, h - 16),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 220, 150), 1, cv2.LINE_AA)
        cv2.putText(frame, "Say: fire / water / air / earth  (or keys 1-4, 0=idle)  |  Q to quit",
                    (14, h - 40), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (180, 180, 180), 1,
                    cv2.LINE_AA)
