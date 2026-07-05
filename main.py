"""
Avatar-inspired elemental bending system.

Idle -> voice command ("fire"/"water"/"air"/"earth") -> activate element ->
aura follows both hands -> gestures trigger attacks -> both fists held OR
both wrists below hips -> deactivate -> back to Idle.

Special two-hand move: thrust both hands toward the camera (they'll look
bigger in frame) to trigger each element's big "camera blast" — fire
explosion, water splash, wind spiral burst, or rock shard shockwave.

Run:
    python main.py                          # webcam 0, cloud voice commands
    python main.py --no-voice               # keys 1-4 (fire/water/air/earth), 0=idle
    python main.py --engine vosk --vosk-model PATH   # offline, low-latency voice
    python main.py --camera 1                # pick a different webcam
"""

import argparse
import time

import cv2

from camera import Camera
from tracker import HandTracker
from gestures import GestureRecognizer, TwoHandGestures
from renderer import Renderer
from voice import VoiceListener, VoskVoiceListener

from effects.fire import FireEffect
from effects.water import WaterEffect
from effects.air import AirEffect
from effects.earth import EarthEffect

ELEMENTS = {
    "fire": FireEffect,
    "water": WaterEffect,
    "air": AirEffect,
    "earth": EarthEffect,
}

FIST_EXIT_HOLD = 0.6         # seconds both fists must be held to exit
HANDS_DOWN_EXIT_HOLD = 0.6   # seconds both wrists must stay below hips to exit
ATTACK_COOLDOWN = 0.15       # seconds between attack triggers per hand (reduced for responsiveness)
CAMERA_BLAST_COOLDOWN = 0.5  # seconds between camera-blast triggers (reduced for responsiveness)


class BendingApp:
    def __init__(self, cam_index=0, width=1280, height=720, use_voice=True,
                 voice_engine="google", vosk_model=None):
        self.camera = Camera(cam_index, width, height).start()
        self.tracker = HandTracker(self.camera.width, self.camera.height)
        self.renderer = Renderer()
        self.gesture_left = GestureRecognizer()
        self.gesture_right = GestureRecognizer()
        self.two_hand = TwoHandGestures()

        self.use_voice = use_voice
        self.voice = None
        if use_voice:
            try:
                if voice_engine == "vosk":
                    if not vosk_model:
                        raise ValueError("--engine vosk requires --vosk-model PATH")
                    self.voice = VoskVoiceListener(vosk_model)
                else:
                    self.voice = VoiceListener()
                self.voice.start()
            except Exception as e:
                print(f"[main] Voice recognition disabled ({e}). Use keys 1-4 / 0 instead.")
                self.use_voice = False

        self.active_element_name = None
        self.active_effect = None

        self._fist_timer = 0.0
        self._hands_down_timer = 0.0
        self._left_attack_cd = 0.0
        self._right_attack_cd = 0.0
        self._camera_blast_cd = 0.0

        self._prev_time = time.time()
        self._fps = 0.0

    # ---- element lifecycle -------------------------------------------------
    def activate_element(self, name):
        if name not in ELEMENTS:
            return
        if self.active_effect:
            self.active_effect.clear()
        self.active_element_name = name
        self.active_effect = ELEMENTS[name]()
        self.gesture_left.reset()
        self.gesture_right.reset()
        print(f"[state] Activated {name}")

    def deactivate_element(self):
        if self.active_effect:
            self.active_effect.clear()
        self.active_element_name = None
        self.active_effect = None
        print("[state] Returned to idle")

    # ---- exit condition checks ---------------------------------------------
    def _check_exit_conditions(self, left, right, pose, dt):
        both_fists = left.present and right.present and left.is_fist() and right.is_fist()
        self._fist_timer = self._fist_timer + dt if both_fists else 0.0

        hands_down = False
        hip_y = pose.hip_y()
        if hip_y is not None and left.present and right.present:
            hands_down = left.wrist[1] > hip_y and right.wrist[1] > hip_y
        self._hands_down_timer = self._hands_down_timer + dt if hands_down else 0.0

        if self._fist_timer >= FIST_EXIT_HOLD or self._hands_down_timer >= HANDS_DOWN_EXIT_HOLD:
            self.deactivate_element()
            self._fist_timer = 0.0
            self._hands_down_timer = 0.0

    # ---- per-frame element update -------------------------------------------
    def _update_active_element(self, left, right, now, dt):
        effect = self.active_effect

        for hand, recognizer, cd_attr in (
            (left, self.gesture_left, "_left_attack_cd"),
            (right, self.gesture_right, "_right_attack_cd"),
        ):
            effect.spawn_aura(hand, dt)
            # Continuous stream while a fist is held forward (e.g. fire jet);
            # a no-op for elements that don't override it.
            effect.spawn_fist_jet(hand, dt)

            gesture = recognizer.update(hand, now)
            cooldown = getattr(self, cd_attr)
            if gesture != "none" and cooldown <= 0 and hand.present:
                effect.spawn_attack(gesture, hand)
                setattr(self, cd_attr, ATTACK_COOLDOWN)
            setattr(self, cd_attr, max(0.0, getattr(self, cd_attr) - dt))

        self._camera_blast_cd = max(0.0, self._camera_blast_cd - dt)
        if self.two_hand.hands_approaching_camera(left, right) and self._camera_blast_cd <= 0:
            effect.spawn_camera_blast(left, right)
            self._camera_blast_cd = CAMERA_BLAST_COOLDOWN
        elif self._camera_blast_cd <= 0:
            combo = (
                self.two_hand.hands_together(left, right)
                or self.two_hand.hands_spread(left, right)
                or self.two_hand.both_forward_fast(left, right)
                or self.two_hand.both_moving_up(left, right)
            )
            if combo and self._left_attack_cd <= 0 and self._right_attack_cd <= 0:
                effect.spawn_combo_attack(left, right)
                self._left_attack_cd = ATTACK_COOLDOWN
                self._right_attack_cd = ATTACK_COOLDOWN

        effect.update(dt)

    # ---- main loop ------------------------------------------------------------
    def run(self):
        try:
            while True:
                frame = self.camera.read()
                if frame is None:
                    continue

                now = time.time()
                dt = max(1e-3, now - self._prev_time)
                self._prev_time = now
                self._fps = 0.9 * self._fps + 0.1 * (1.0 / dt)

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                left, right, pose = self.tracker.process(rgb)

                if self.use_voice and self.voice:
                    cmd = self.voice.poll()
                    if cmd:
                        self.activate_element(cmd)

                if self.active_effect:
                    self._check_exit_conditions(left, right, pose, dt)
                if self.active_effect:
                    self._update_active_element(left, right, now, dt)

                self.renderer.draw_hand_skeleton(frame, left)
                self.renderer.draw_hand_skeleton(frame, right)
                if self.active_effect:
                    self.active_effect.draw(frame)

                voice_text = self.voice.last_heard if (self.voice and self.use_voice) else ""
                self.renderer.draw_hud(frame, self.active_element_name, voice_text, self._fps)

                cv2.imshow("Elemental Bending", frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                manual = {ord('1'): "fire", ord('2'): "water",
                          ord('3'): "air", ord('4'): "earth"}
                if key in manual:
                    self.activate_element(manual[key])
                if key == ord('0'):
                    self.deactivate_element()
        finally:
            self.shutdown()

    def shutdown(self):
        self.camera.release()
        self.tracker.close()
        if self.voice:
            self.voice.stop()
        cv2.destroyAllWindows()


def parse_args():
    parser = argparse.ArgumentParser(description="Avatar-style elemental bending")
    parser.add_argument("--camera", type=int, default=0, help="webcam index")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--no-voice", action="store_true",
                         help="Disable microphone voice commands; use keys 1-4 / 0 instead")
    parser.add_argument("--engine", choices=["google", "vosk"], default="google",
                         help="Voice engine: 'google' (cloud, default) or "
                              "'vosk' (offline, lower latency; needs --vosk-model)")
    parser.add_argument("--vosk-model", type=str, default=None,
                         help="Path to a downloaded Vosk model folder (required for --engine vosk)")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    app = BendingApp(cam_index=args.camera, width=args.width, height=args.height,
                      use_voice=not args.no_voice, voice_engine=args.engine,
                      vosk_model=args.vosk_model)
    app.run()
