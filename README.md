# GestureControl

## Get the project

Run in PowerShell with Git and Python 3.14 installed:

```powershell
git clone https://github.com/davidcipher/GestureControl.git
cd GestureControl
Invoke-WebRequest -Uri 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task' -OutFile 'hand_landmarker.task'
```

Then follow the environment setup below before launching. Virtual environments and third-party model files are not committed. Launch from your cloned project folder using .\.venv\Scripts\python.exe main.py.


Small Windows webcam mouse controller using Python, OpenCV, MediaPipe and PyAutoGUI. One mirrored webcam window, green hand landmarks, index-tip cursor movement, smoothed movement and thumb/index pinch to left-click. FPS measures completed processing loops, not the camera's advertised rate. No recording or separate GUI.

## Run (PowerShell)

```powershell
# From your cloned project folder:
.\.venv\Scripts\python.exe main.py
```

Starts **paused**. Show one hand, focus the webcam window, and press **A** to activate. Open thumb and index before pinching. Hold a pinch for only one click; release before the next. Clicks have a 0.45-second cooldown and separate close/open thresholds to reduce chatter.

**Space** pauses when the preview is focused. **Esc** stops globally, including when another app has focus. Moving the physical mouse into a primary-screen corner triggers PyAutoGUI's fail-safe on the next mouse operation. Ctrl+C in the terminal or closing the preview also exits. Tracking loss temporarily stops mouse output without deactivating control. Movement resumes automatically when your hand returns. Open thumb and index again before a new pinch-click. Press Space in the preview to deactivate; press A to activate again. Camera failure exits. No mouse buttons are held down.

## Safe checks

```powershell
.\.venv\Scripts\python.exe main.py --check
.\.venv\Scripts\python.exe main.py --dry-run
```

Check mode processes 30 webcam frames with no mouse output or preview. Dry-run displays the preview and supports activation but never moves or clicks. For another webcam add `--camera 1`.

Use good lighting, keep one entire hand visible, and close other camera apps. Allow desktop apps access under Windows Settings > Privacy & security > Camera. The primary monitor is supported. Check mirror direction, green landmarks, movement, one click per pinch, automatic movement recovery after tracking loss, and Esc while another app is focused. Real cursor/click behavior should first be tried over an empty desktop area.

## Recreate environment

Environment configured with Python 3.14 on Windows. The app and webcam have not been tested. MediaPipe includes the OpenCV contrib distribution, which provides `cv2`; do not also install opencv-python in this environment.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Keep `hand_landmarker.task` beside main.py. Model source: https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
MediaPipe guide: https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker/python
Inference runs locally. No images are saved or uploaded.
