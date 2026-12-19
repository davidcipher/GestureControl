"""Small Windows webcam mouse controller. Starts paused; Esc stops globally."""
import argparse
import ctypes
import math
import threading
import time
from pathlib import Path

import cv2
import mediapipe as mp
import pyautogui

EDGES = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
         (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),
         (15,16),(13,17),(0,17),(17,18),(18,19),(19,20)]


class Control:
    def __init__(self):
        self.active = False
        self.ready = False
        self.closed = False
        self.last_click = -math.inf
        self.position = None

    def pause(self):
        self.active = self.ready = self.closed = False
        self.position = None

    def activate(self):
        self.pause()
        self.active = True

    def update(self, x, y, ratio, now, dt):
        if not self.active:
            return None, False
        if self.position is None:
            self.position = tuple(map(float, pyautogui.position()))
        click = False
        if ratio > 0.55:
            self.ready, self.closed = True, False
        elif ratio < 0.38 and not self.closed:
            self.closed = True
            if self.ready and now-self.last_click >= 0.45:
                click = True
                self.last_click = now
            self.ready = False
        # Keep the cursor steady during a pinch, including the click frame.
        if not self.closed:
            alpha = 1 - math.exp(-min(dt, 0.1) / 0.08)
            self.position = tuple(a + alpha * (b-a) for a,b in zip(self.position,(x,y)))
        return self.position, click


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--camera', type=int, default=0)
    parser.add_argument('--dry-run', action='store_true', help='Never move or click the mouse')
    parser.add_argument('--check', action='store_true', help='Check camera/model for 30 frames without mouse output')
    args = parser.parse_args()
    dry = args.dry_run or args.check
    ctypes.windll.user32.SetProcessDPIAware()
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.01
    stop = threading.Event()
    # Independent polling works even when another app owns keyboard focus.
    def emergency():
        while not stop.wait(0.01):
            if ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000:
                stop.set()
    watcher = threading.Thread(target=emergency, daemon=True)
    watcher.start()
    cap = None
    controller = Control()
    title = 'GestureControl'
    try:
        model = Path(__file__).with_name('hand_landmarker.task')
        if not model.is_file():
            raise RuntimeError('Missing hand_landmarker.task beside main.py.')
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO, num_hands=1,
            min_hand_detection_confidence=0.65, min_hand_presence_confidence=0.65,
            min_tracking_confidence=0.65)
        with mp.tasks.vision.HandLandmarker.create_from_options(options) as detector:
            cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
            if not cap.isOpened():
                raise RuntimeError('Camera unavailable. Close other camera apps and check Windows camera permissions.')
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            width, height = pyautogui.size()
            last = start = time.perf_counter()
            fps_start, fps_count, fps = start, 0, 0.0
            frames = hands = 0
            timestamp = -1
            if not args.check:
                cv2.namedWindow(title)
            while not stop.is_set():
                ok, frame = cap.read()
                if not ok:
                    controller.pause()
                    raise RuntimeError('Camera frame lost; control stopped.')
                frame = cv2.flip(frame, 1)
                now = time.perf_counter()
                dt, last = now-last, now
                timestamp = max(timestamp+1, int((now-start)*1000))
                result = detector.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,
                    data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), timestamp)
                if stop.is_set():
                    break
                landmarks = result.hand_landmarks
                if not landmarks:
                    # Stay activated, but discard stale cursor and pinch state.
                    controller.ready = controller.closed = False
                    controller.position = None
                else:
                    hands += 1
                    points = landmarks[0]
                    fh, fw = frame.shape[:2]
                    xy = [(int(p.x*fw), int(p.y*fh)) for p in points]
                    for a,b in EDGES:
                        cv2.line(frame, xy[a], xy[b], (0,255,0), 2)
                    for point in xy:
                        cv2.circle(frame, point, 4, (0,255,0), -1)
                    distance = lambda a,b: math.hypot((points[a].x-points[b].x)*fw, (points[a].y-points[b].y)*fh)
                    ratio = distance(4,8) / max(distance(5,17), 1)
                    # Central camera region maps to the primary screen; leave corners for fail-safe.
                    x = 1 + min(1,max(0,(points[8].x-0.12)/0.76))*(width-3)
                    y = 1 + min(1,max(0,(points[8].y-0.12)/0.76))*(height-3)
                    position, click = controller.update(x,y,ratio,now,dt)
                    if position is not None and not dry and not stop.is_set():
                        pyautogui.moveTo(*map(round, position))
                        if click and not stop.is_set():
                            pyautogui.click(button='left')
                frames += 1
                fps_count += 1
                end = time.perf_counter()
                if end-fps_start >= 0.5:
                    fps = fps_count/(end-fps_start)
                    fps_start, fps_count = end, 0
                if args.check:
                    if frames >= 30:
                        print(f'PASS: {frames} frames, {fw if landmarks else frame.shape[1]}x{frame.shape[0]}, '
                              f'{frames/(end-start):.1f} processing FPS; hand frames={hands}; screen={width}x{height}; mouse output disabled')
                        break
                    continue
                state = ('ACTIVE' if landmarks else 'WAITING FOR HAND') if controller.active else 'PAUSED'
                cv2.putText(frame, f'{state} | {fps:.1f} FPS' + (' | DRY RUN' if dry else ''),
                            (10,25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 2)
                cv2.putText(frame, 'A: activate | Space: pause | Esc: STOP', (10,50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 1)
                cv2.imshow(title, frame)
                key = cv2.waitKey(1) & 0xFF
                if key == 27 or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                    break
                if key == 32:
                    controller.pause()
                elif key in (ord('a'),ord('A')) and landmarks:
                    controller.activate()
    except pyautogui.FailSafeException:
        print('Stopped by PyAutoGUI corner fail-safe.')
    except KeyboardInterrupt:
        print('Stopped.')
    except Exception as exc:
        print(f'GestureControl: {exc}')
        return 1
    finally:
        controller.pause()
        stop.set()
        watcher.join(timeout=0.2)
        if cap is not None:
            cap.release()
        cv2.destroyAllWindows()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
