"""
Debug script to diagnose why camera blast gesture isn't triggering.
Monitors hand scale velocity and logs when the gesture should trigger.
"""

import time
import cv2
from camera import Camera
from tracker import HandTracker
from gestures import TwoHandGestures

def main():
    camera = Camera(0, 1280, 720).start()
    tracker = HandTracker(camera.width, camera.height)
    two_hand = TwoHandGestures()
    
    print("[DEBUG] Starting camera blast gesture detection monitor...")
    print("Push both hands toward the camera to test.")
    print("Watch the scale_velocity values below.")
    print("=" * 70)
    
    frame_count = 0
    while True:
        frame = camera.read()
        if frame is None:
            continue
        
        frame_count += 1
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        left, right, pose = tracker.process(rgb)
        now = time.time()
        
        if left.present and right.present:
            # Print detailed hand state info every 5 frames
            if frame_count % 5 == 0:
                print(f"\n[Frame {frame_count}]")
                print(f"  LEFT  scale={left.scale:6.1f} scale_velocity={left.scale_velocity:7.1f}")
                print(f"  RIGHT scale={right.scale:6.1f} scale_velocity={right.scale_velocity:7.1f}")
                
                # Check each threshold individually
                left_passes = left.scale_velocity > 110
                right_passes = right.scale_velocity > 110
                both_pass = left_passes and right_passes
                
                print(f"  LEFT passes thresh(110):  {left_passes}")
                print(f"  RIGHT passes thresh(110): {right_passes}")
                print(f"  BOTH HANDS APPROACHING:  {both_pass}")
                print(f"  hands_approaching_camera() = {two_hand.hands_approaching_camera(left, right)}")
                
                if both_pass:
                    print("  >>> CAMERA BLAST SHOULD TRIGGER! <<<")
        else:
            if frame_count % 30 == 0:
                print(f"[Frame {frame_count}] Waiting for both hands...")
        
        # Display frame with a label
        cv2.putText(frame, "CAMERA BLAST DEBUG - Push hands toward camera", 
                    (20, 40), cv2.cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        if left.present and right.present:
            text = f"L:{left.scale_velocity:6.1f} R:{right.scale_velocity:6.1f}"
            color = (0, 255, 0) if two_hand.hands_approaching_camera(left, right) else (0, 0, 255)
            cv2.putText(frame, text, (20, 80), cv2.cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        
        cv2.imshow("Camera Blast Debug", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
    
    camera.stop()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
