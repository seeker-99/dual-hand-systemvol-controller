# Dual-hand-systemvol-controller
Touchless system volume control using real-time hand tracking (OpenCV + MediaPipe) and Windows Core Audio API (pycaw). Supports dual-hand detection, gesture-based locking, and live visual feedback.

# 🖐️ Gesture Volume Control

Control your Windows volume with hand gestures — no mouse, no keyboard. Real-time dual-hand tracking with gesture-based locking, built with OpenCV, MediaPipe, and pycaw.


## ✨ Features

- **Real-time hand tracking** using MediaPipe, rendered over a live webcam feed
- **Volume mapped to palm height** — move your hand up/down to raise/lower system volume
- **Dual-hand detection** — if both hands are visible, the app automatically tracks whichever hand is actively moving
- **Gesture-based locking** — hold a fist for a set number of frames to lock the volume in place and ignore further hand movement
- **Live visual feedback** — custom Gaussian-shaded volume bar, FPS counter, and on-screen status (`CALIBRATING...` / `READY` / `LOCKED`)
- **One-key reset** — press `R` to unlock and recalibrate at any time

![Demo](demo_video.gif)

## 🧠 How it works

1. Each frame is passed through MediaPipe's hand landmark detector via a custom `HandTrackingModule`.
2. The vertical position of the palm (midpoint between the wrist and palm-base landmarks) is mapped to a 0–100% volume range.
3. That percentage is applied to the system volume using the Windows Core Audio API's **scalar** interface (`SetMasterVolumeLevelScalar`), which maps linearly to what the native Windows volume slider shows.
4. A short calibration window (a minimum number of frames) has to pass before gestures are "confirmed," so the app doesn't lock in on a false reading right at startup.
5. Making a fist (all four fingertips curled below their knuckle joints) for ~10 consecutive frames locks the current volume and freezes further adjustment until reset.

## 🛠️ Tech stack

| Component | Purpose |
|---|---|
| [OpenCV](https://opencv.org/) | Webcam capture and on-screen rendering |
| [MediaPipe](https://developers.google.com/mediapipe) | Hand landmark detection |
| [pycaw](https://github.com/AndreMiras/pycaw) | Windows Core Audio API bindings (system volume control) |
| NumPy | Interpolation / range mapping |

## ⚙️ Requirements

- Windows OS (uses the Windows Core Audio API via `pycaw` — not cross-platform)
- Python 3.8+
- A webcam

## 📦 Installation

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
pip install -r requirements.txt
```

**`requirements.txt`:**
```
opencv-python
mediapipe
numpy
pycaw
comtypes
```

## ▶️ Usage

```bash
python GestureVolumeControl.py
```

- Raise or lower your hand to adjust volume
- Make a fist and hold it to lock the current volume level
- Press `R` to reset and start adjusting again
- Press `Q` to quit
