# Avatar-Style Elemental Bending

Real-time webcam app: say **"fire"**, **"water"**, **"air"**, or **"earth"** and
that element's particles wrap around both your hands. Hand gestures (punch,
swipe, push, pull, circle, fast/slow movement, and two-hand combos) trigger
element-specific attacks. Close both fists or drop both hands below your hips
to dismiss the element and return to idle.

**NEW:** Push both hands toward the camera to trigger a massive two-hand "camera blast"
— each element has a unique radial burst effect (fire explosion, water splash, air
spirals, earth shockwave).

## Setup

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

`PyAudio` sometimes needs a system package first:
- macOS: `brew install portaudio`
- Debian/Ubuntu: `sudo apt install portaudio19-dev`
- Windows: usually installs fine via pip / a prebuilt wheel.

## Run

```bash
python main.py                           # webcam 0, voice commands via microphone
python main.py --no-voice                # no mic — use keys 1-4 (fire/water/air/earth), 0 = idle
python main.py --camera 1                # pick a different webcam index
python main.py --engine vosk --vosk-model PATH   # offline voice recognition
python main.py --width 1920 --height 1080
```

Press **Q** to quit.

## How it works

```
Idle → voice command → activate element → spawn aura on both hands
     → track motion → recognize gesture → spawn attack particles
     → continue tracking → (both fists OR both wrists below hips)
     → clear particles → back to Idle
```

- **tracker.py** — MediaPipe Hands (21 landmarks/hand, both hands independently)
  + MediaPipe Pose (hips, for the "hands below hips" exit check). Derives palm
  center, rotation, an openness score (fist vs. open hand), and per-hand
  velocity each frame.
- **gestures.py** — turns a rolling window of one hand's position/velocity into
  a discrete gesture: `swipe`, `punch`, `push`, `pull`, `circle`, `fast`, `slow`.
  Reduced history length (8 frames) for faster response time. A separate
  `TwoHandGestures` helper detects hands-together, hands-spread, both-hands-fast/up
  for combo moves, and **hands-approaching-camera** for the camera blast.
- **particles.py** — a small reusable particle engine (position, velocity,
  lifetime, size, rotation, opacity, color, gravity, wind). Each element
  configures color palettes, spawn shapes, and forces differently but all four
  share this one engine.
- **effects/fire.py / water.py / air.py / earth.py** — each subclasses
  `effects/base.py:ElementEffect` and implements `spawn_aura` (continuous
  particles following the hand) and `spawn_attack` / `spawn_combo_attack`
  (bursts triggered by a recognized gesture).
- **voice.py** — background thread using `SpeechRecognition` (Google Web
  Speech by default, so it needs internet) so listening never blocks the
  camera loop. Swap in Vosk/faster-whisper here for fully offline recognition
  — `main.py` only depends on `VoiceListener.poll()` returning one of
  `"fire"/"water"/"air"/"earth"`.
- **camera.py** — threaded `VideoCapture` reader for smooth FPS.
- **renderer.py** — draws the hand skeleton and the HUD (active element, FPS,
  last heard phrase, key hints).
- **main.py** — the state machine and main loop tying all of the above together.

## Gestures → attacks

### Single-Hand Attacks

| Element | Gesture | Attack |
|---|---|---|
| Fire | **Punch** (fist forward fast) | Fireball jet |
| Fire | **Swipe** (horizontal) | Flame wave |
| Fire | **Circle** | Fire vortex |
| Water | **Swipe** (horizontal) | Water wave |
| Water | **Pull** (upward) | Water whip |
| Water | **Circle** | Water vortex |
| Air | **Push** (palm forward) | Air blast (spiral wisps) |
| Air | **Circle** | Tornado |
| Air | **Fast swipe** | Gust |
| Earth | **Punch** (fist forward) | Rock projectile |
| Earth | **Up motion** (fast) | Rock pillar |
| Earth | **Down motion** (fast) | Ground slam |

### Two-Hand Attacks

| Trigger | Effect | All Elements |
|---|---|---|
| **Hands together** | Hands close to each other | Combo attack (element-specific) |
| **Hands spread** | Hands far apart | Combo attack burst |
| **Both hands forward** | Both hands push fast | Powerful forward attack |
| **Both hands up** | Both hands moving upward | Upward burst |
| **CAMERA BLAST** ⭐ | **Push both hands toward camera** (hands grow in frame) | Massive radial explosion — Fire: 160+ particles • Water: splash splash • Air: twin spirals • Earth: rock shockwave |

### Performance & Detection

**v2.0 improvements:**
- ✅ **Camera blast now works** — threshold lowered from 110 → 50 px/sec (realistic hand approach speed)
- ✅ **2.3x faster response** — gesture cooldown reduced from 0.35s → 0.15s
- ✅ **Faster gesture recognition** — detection buffer reduced from 15 → 8 frames
- ✅ **Realistic textures** — glow mode (fire/air), flow mode (water), shaded rocks (earth)
- ✅ **Stable tracking** — frame counter prevents false triggers from jitter

## Design notes / deviations from a literal spec

- **Rendering** is done with OpenCV (`cv2`)/NumPy compositing directly onto the
  webcam frame rather than Pygame/ModernGL, but with three material-specific
  render modes so it reads like actual fire/water/rock instead of flat dots:
  - **glow** (fire, air): particles are painted onto a float buffer, Gaussian-
    blurred into a soft bloom, then screen-blended onto the frame with crisp
    bright cores drawn on top — a real halo instead of a hard-edged circle.
  - **flow** (water): each particle draws a short motion-blur streak from its
    previous position plus a specular highlight glint, so it reads as moving
    liquid rather than static droplets.
  ## Debug Tools

Two debug scripts are included to help tune gesture detection:

```bash
python debug_gestures.py      # Real-time gesture recognition monitor
python debug_camera_blast.py  # Camera blast hand-scale velocity debug
```
    with a light/dark shaded edge for a pseudo-3D chunk look, not flat squares.

  If you want true shader effects (heat-distortion refraction, real bloom via
  HDR), the cleanest path is a ModernGL post-process pass using the OpenCV
  frame as an input texture and the particle list as instanced sprites.

- **Gestures now use hand *shape*, not just direction**, matching the
  reference art: a closed fist thrown forward is a **punch** (fire jet /
  fireball), an open palm pushed forward is a **push** (air blast). This
  is decided per-frame from `HandState.is_fist()`, not gesture velocity alone.

- **"Both hands toward the camera" is its own move**, detected via
  `TwoHandGestures.hands_approaching_camera` — since a single webcam can't
  measure true depth, this uses the hand's apparent size growing quickly
  (wrist-to-knuckle span) as a stand-in for "reaching toward the lens." It
  triggers each element's `spawn_camera_blast`: a fire explosion, a big
  radial water splash (the two-hands-forward pose from the reference image),
  a twin curling wind-spiral burst, or a shockwave of rock shards.

- **Voice recognition** defaults to cloud speech (Google Web Speech via
  `SpeechRecognition`) for accuracy with zero setup, but is tuned for
  responsiveness: it uses `listen_in_background` (mic stays open continuously
  instead of being re-opened every loop), short pause/phrase thresholds so a
  single word ends its listening window almost immediately, and each word's
  network recognition call runs on its own thread so capturing the *next*
  word never waits on the previous one's round trip. There's still an
  unavoidable ~200–500ms network delay per word.

  For genuinely instant, offline detection (no network delay at all), use the
  **Vosk** engine instead — it streams partial transcripts as you speak, so it
  can catch a keyword mid-utterance:
  ```bash
  pip install vosk sounddevice
  # download & unzip a small model:
  # https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  python main.py --engine vosk --vosk-model /path/to/vosk-model-small-en-us-0.15
  ```

- Gesture thresholds (`fast_thresh`, `slow_thresh`, `together_thresh`, the
  camera-approach `scale_velocity` threshold, etc. in `gestures.py`/`tracker.py`)
  are tuned for a ~1280x720 frame at arm's length from the camera; adjust them
  if your setup differs.

## Extending

- New element: add `effects/<name>.py` subclassing `ElementEffect`
  (implement `spawn_aura`, `spawn_attack`, `spawn_combo_attack`, and
  `spawn_camera_blast`; `spawn_fist_jet` is optional), register it in
  `ELEMENTS` in `main.py`, and add the voice keyword to both
  `VoiceListener.COMMANDS` and `VoskVoiceListener.COMMANDS`.
- New gesture: extend `GestureRecognizer._classify()` (single-hand) or
  `TwoHandGestures` (two-hand), then handle the new gesture string in each
  effect's `spawn_attack`.
