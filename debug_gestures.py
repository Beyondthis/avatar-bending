"""
Real-time gesture detection debugger.
Shows which gestures are recognized and their current velocity/movement values.
"""

import time
import math
import cv2
from camera import Camera
from tracker import HandTracker
from gestures import GestureRecognizer, TwoHandGestures

def main():
    camera = Camera(0, 1280, 720).start()
    tracker = HandTracker(camera.width, camera.height)
    gesture_left = GestureRecognizer()
    gesture_right = GestureRecognizer()
    two_hand = TwoHandGestures()
    
    print("[DEBUG] GESTURE DETECTION MONITOR")
    print("=" * 70)
    print("Try each gesture and watch the output below.")
    print("Press 'q' to quit.\n")
    
    frame_count = 0
    while True:
        frame = camera.read()
        if frame is None:
            continue
        
        frame_count += 1
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        left, right, pose = tracker.process(rgb)
        now = time.time()
        
        # Update gestures
        left_gesture = gesture_left.update(left, now)
        right_gesture = gesture_right.update(right, now)
        
        # Print every 10 frames
        if frame_count % 10 == 0:
            print(f"\n[Frame {frame_count}]")
            
            if left.present:
                speed_l = math.hypot(*left.velocity)
                print(f"LEFT:  gesture={left_gesture:8s} | speed={speed_l:6.0f} px/s | fist={left.is_fist()}")
            else:
                print(f"LEFT:  NOT DETECTED")
            
            if right.present:
                speed_r = math.hypot(*right.velocity)
                print(f"RIGHT: gesture={right_gesture:8s} | speed={speed_r:6.0f} px/s | fist={right.is_fist()}")
            else:
                print(f"RIGHT: NOT DETECTED")
            
            if left.present and right.present:
                two_hand_gesture = ""
                if two_hand.hands_together(left, right):
                    two_hand_gesture += "TOGETHER "
                if two_hand.hands_spread(left, right):
                    two_hand_gesture += "SPREAD "
                if two_hand.both_forward_fast(left, right):
                    two_hand_gesture += "BOTH_FAST "
                if two_hand.both_moving_up(left, right):
                    two_hand_gesture += "BOTH_UP "
                if two_hand.hands_approaching_camera(left, right):
                    two_hand_gesture += "CAMERA_BLAST "
                
                if two_hand_gesture:
                    print(f"TWO-HAND: {two_hand_gesture}")
        
        # Draw on frame
        cv2.putText(frame, "GESTURE DEBUG - Try hand movements", 
                    (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        if left.present:
            speed_l = math.hypot(*left.velocity)
            text = f"L: {left_gesture} ({speed_l:.0f} px/s)"
            color = (0, 255, 0) if left_gesture != "none" else (255, 255, 255)
            cv2.putText(frame, text, (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        if right.present:
            speed_r = math.hypot(*right.velocity)
            text = f"R: {right_gesture} ({speed_r:.0f} px/s)"
            color = (0, 255, 0) if right_gesture != "none" else (255, 255, 255)
            cv2.putText(frame, text, (20, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        cv2.imshow("Gesture Debug", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
    
    camera.stop()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
