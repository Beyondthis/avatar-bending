"""
Wraps MediaPipe Hands + Pose to expose per-hand state (wrist, palm center,
rotation, openness, velocity) and hip position for exit-condition checks.
"""

import time

import mediapipe as mp

from utils.geometry import distance, angle_deg


class HandState:
    def __init__(self, label):
        self.label = label  # "Left" / "Right"
        self.present = False
        self.landmarks = None       # list of 21 (x, y) pixel coords
        self.wrist = None
        self.palm_center = None
        self.rotation = 0.0
        self.openness = 0.0         # ~0 (fist) .. ~1+ (open)
        self.velocity = (0.0, 0.0)  # px/sec, of palm center
        self.scale = 0.0            # wrist-to-knuckle span; a depth proxy
        self.scale_velocity = 0.0   # px/sec growth -> hand approaching camera
        self._prev_center = None
        self._prev_time = None
        self._prev_scale = None
        self._frames_since_present = 0  # track how many frames hand has been visible

    def is_fist(self):
        return self.present and self.openness < 0.28

    def update_from_landmarks(self, landmarks_px, now):
        self.present = True
        self.landmarks = landmarks_px
        self.wrist = landmarks_px[0]
        self._frames_since_present += 1

        palm_ids = [0, 5, 9, 13, 17]
        px = sum(landmarks_px[i][0] for i in palm_ids) / len(palm_ids)
        py = sum(landmarks_px[i][1] for i in palm_ids) / len(palm_ids)
        self.palm_center = (px, py)

        middle_mcp = landmarks_px[9]
        self.rotation = angle_deg(self.wrist, middle_mcp)

        tips = [4, 8, 12, 16, 20]
        span = distance(landmarks_px[5], landmarks_px[17]) or 1.0
        openness_vals = [distance(landmarks_px[t], self.palm_center) for t in tips]
        avg_open = sum(openness_vals) / len(openness_vals)
        self.openness = max(0.0, min(1.5, avg_open / (span * 1.1)))

        # A single webcam can't measure depth directly, but a hand's apparent
        # size in the frame grows as it moves toward the camera. We use the
        # wrist-to-middle-knuckle span as that size proxy.
        scale = distance(self.wrist, landmarks_px[9])

        if self._prev_center is not None and self._prev_time is not None:
            dt = max(1e-3, now - self._prev_time)
            vx = (px - self._prev_center[0]) / dt
            vy = (py - self._prev_center[1]) / dt
            self.velocity = (vx, vy)
            if self._prev_scale is not None:
                self.scale_velocity = (scale - self._prev_scale) / dt
        self._prev_center = (px, py)
        self._prev_scale = scale
        self._prev_time = now
        self.scale = scale

    def mark_absent(self):
        self.present = False
        self.velocity = (0.0, 0.0)
        self.scale_velocity = 0.0
        self._prev_center = None
        self._prev_scale = None
        self._frames_since_present = 0


class PoseState:
    def __init__(self):
        self.present = False
        self.left_hip = None
        self.right_hip = None

    def hip_y(self):
        ys = [p[1] for p in (self.left_hip, self.right_hip) if p]
        return sum(ys) / len(ys) if ys else None


class HandTracker:
    """Wraps MediaPipe Hands + Pose for dual-hand + body tracking."""

    def __init__(self, cam_width, cam_height, detection_conf=0.6, tracking_conf=0.6):
        self.w = cam_width
        self.h = cam_height
        self.mp_hands = mp.solutions.hands
        self.mp_pose = mp.solutions.pose

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=detection_conf,
            min_tracking_confidence=tracking_conf,
        )
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=0,
            min_detection_confidence=detection_conf,
            min_tracking_confidence=tracking_conf,
        )

        self.left = HandState("Left")
        self.right = HandState("Right")
        self.pose_state = PoseState()

    def process(self, frame_rgb):
        now = time.time()
        hand_results = self.hands.process(frame_rgb)
        pose_results = self.pose.process(frame_rgb)

        seen = {"Left": False, "Right": False}
        if hand_results.multi_hand_landmarks and hand_results.multi_handedness:
            for lm, handedness in zip(hand_results.multi_hand_landmarks,
                                       hand_results.multi_handedness):
                # NOTE: frame is mirrored (selfie-view) before this point, and
                # MediaPipe's handedness label already accounts for a mirrored
                # image, so "Left"/"Right" here matches what the user sees.
                label = handedness.classification[0].label
                px = [(int(p.x * self.w), int(p.y * self.h)) for p in lm.landmark]
                target = self.left if label == "Left" else self.right
                target.update_from_landmarks(px, now)
                seen[label] = True

        if not seen["Left"]:
            self.left.mark_absent()
        if not seen["Right"]:
            self.right.mark_absent()

        self.pose_state.present = bool(pose_results.pose_landmarks)
        if pose_results.pose_landmarks:
            lm = pose_results.pose_landmarks.landmark
            LH = self.mp_pose.PoseLandmark.LEFT_HIP.value
            RH = self.mp_pose.PoseLandmark.RIGHT_HIP.value
            self.pose_state.left_hip = (lm[LH].x * self.w, lm[LH].y * self.h)
            self.pose_state.right_hip = (lm[RH].x * self.w, lm[RH].y * self.h)
        else:
            self.pose_state.left_hip = None
            self.pose_state.right_hip = None

        return self.left, self.right, self.pose_state

    def close(self):
        self.hands.close()
        self.pose.close()
