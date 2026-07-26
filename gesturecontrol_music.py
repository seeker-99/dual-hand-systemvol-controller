# -*- coding: utf-8 -*-
"""
Created on Thu Dec 11 22:42:26 2025

@author: SHUBHAM
"""

import cv2
import time
import numpy as np
import HandTrackingModule as htm
import math
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

wCam, hCam = 640, 480

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(3, wCam)
cap.set(4, hCam)
cap.set(cv2.CAP_PROP_FPS, 30)
pTime = 0

detector = htm.handDetector(detec_con=0.7, maxHands=2)

devices = AudioUtilities.GetSpeakers()
interface = devices._dev.Activate(
    IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(interface, POINTER(IAudioEndpointVolume))

# NOTE: We now use the Scalar API (0.0-1.0), which maps linearly to what
# Windows' own volume slider/OSD displays. The old dB-based API
# (GetMasterVolumeLevel / SetMasterVolumeLevel) is logarithmic, so linearly
# interpolating palm height against dB range caused the displayed % to not
# match the actual Windows volume slider position.
volPer = 0

frameCount      = 0
palmYTop        = 150
palmYBottom     = 400

volumeLocked    = False
adjustmentDone  = False
fistFrames      = 0

FIST_CONFIRM    = 10
MIN_ADJUSTMENTS = 10

prevPalmY = [None, None]


# ── Safety check to find if hand exists and get landmarks 
def safe_get_landmarks(detector, img, handNo):
    """Returns lmList only if that hand index actually exists."""
    try:
        if (detector.results and
                detector.results.multi_hand_landmarks and
                len(detector.results.multi_hand_landmarks) > handNo):
            return detector.findPosition(img, handNo=handNo, draw=False)
    except (IndexError, AttributeError):
        pass
    return []


# ── Fist detection
def is_fist(lmList):
    tips = [8, 12, 16, 20]
    mcps = [5,  9, 13, 17]
    for tip, mcp in zip(tips, mcps):
        if lmList[tip][2] < lmList[mcp][2]:
            return False
    return True


# ── Gaussian bar for volume %
def draw_gaussian_bar(img, volPer):
    bar_x      = 50
    bar_top    = 150
    bar_bottom = 400
    bar_width  = 60
    height     = bar_bottom - bar_top

    mu    = 0.5
    sigma = 0.15

    for i in range(height):
        t = 1 - (i / height)

        if t > volPer / 100:
            continue

        gauss       = math.exp(-((t - mu) ** 2) / (2 * sigma ** 2))
        slice_width = int(gauss * bar_width)

        r = int(np.interp(t, [0, 0.5, 1], [0,   255, 255]))
        g = int(np.interp(t, [0, 0.5, 1], [255, 255,   0]))
        b = 0

        y  = bar_top + i
        cx = bar_x + bar_width // 2
        cv2.line(img,
                 (cx - slice_width // 2, y),
                 (cx + slice_width // 2, y),
                 (b, g, r), 1)

    cv2.rectangle(img, (bar_x, bar_top),
                  (bar_x + bar_width, bar_bottom), (200, 200, 200), 1)


while True:
    success, img = cap.read()
    if not success:
        continue

    frameCount += 1

    img = detector.findHands(img)

    # ── Detect both hands
    lmList0 = safe_get_landmarks(detector, img, 0)
    lmList1 = safe_get_landmarks(detector, img, 1)

    # ── Pick the dynamic hand
    lmList = []
    if len(lmList0) != 0 and len(lmList1) != 0:
        y0 = (lmList0[0][2] + lmList0[9][2]) // 2
        y1 = (lmList1[0][2] + lmList1[9][2]) // 2

        move0 = abs(y0 - prevPalmY[0]) if prevPalmY[0] is not None else 0
        move1 = abs(y1 - prevPalmY[1]) if prevPalmY[1] is not None else 0

        lmList = lmList0 if move0 >= move1 else lmList1

        prevPalmY[0] = y0
        prevPalmY[1] = y1

    elif len(lmList0) != 0:
        lmList = lmList0
        prevPalmY[0] = (lmList0[0][2] + lmList0[9][2]) // 2
        prevPalmY[1] = None

    elif len(lmList1) != 0:
        lmList = lmList1
        prevPalmY[1] = (lmList1[0][2] + lmList1[9][2]) // 2
        prevPalmY[0] = None

    else:
        prevPalmY = [None, None]

    if len(lmList) != 0 and not volumeLocked:

        if is_fist(lmList) and adjustmentDone:
            fistFrames += 1
            countdown = (FIST_CONFIRM - fistFrames)//2
            cv2.putText(img, f'FIST DETECTED - LOCKING IN {countdown}',
                        (120, 240), cv2.FONT_HERSHEY_COMPLEX,
                        0.6, (0, 0, 255), 2)

            if fistFrames >= FIST_CONFIRM:
                volumeLocked = True

        else:
            fistFrames = 0

            wrist_y  = lmList[0][2]
            palm_y   = lmList[9][2]
            center_y = (wrist_y + palm_y) // 2
            center_x = (lmList[0][1] + lmList[9][1]) // 2

            cv2.circle(img, (center_x, center_y), 12, (0, 255, 255), cv2.FILLED)
            cv2.line(img, (center_x - 40, center_y),
                          (center_x + 40, center_y), (0, 255, 255), 2)

            volPer = float(np.clip(np.interp(center_y,
                                             [palmYTop, palmYBottom],
                                             [100, 0]), 0, 100))

            # ── FIXED: use the Scalar API (0.0-1.0) instead of dB.
            # dB is logarithmic, so linearly mapping palm height -> dB range
            # caused the displayed % to disagree with what Windows' own
            # volume slider showed. The scalar API is linear 0-1 and maps
            # directly to the Windows UI percentage.
            volScalar = float(np.clip(volPer / 100, 0.0, 1.0))
            volume.SetMasterVolumeLevelScalar(volScalar, None)

            actual_scalar = volume.GetMasterVolumeLevelScalar()
            volPer = float(actual_scalar * 100)

            if frameCount >= MIN_ADJUSTMENTS:
                adjustmentDone = True

            if frameCount % 2 == 0:
                print(f'PalmY: {center_y} | Actual: {int(volPer)}%')

    # ── Lock % ─
    if volumeLocked:
        cv2.putText(img, f'VOLUME LOCKED AT {int(volPer)}%',
                    (120, 240), cv2.FONT_HERSHEY_COMPLEX,
                    0.8, (0, 255, 0), 2)
        cv2.putText(img, 'Press R to reset',
                    (180, 280), cv2.FONT_HERSHEY_COMPLEX,
                    0.6, (200, 200, 200), 1)

    # ── Status update
    status = "LOCKED" if volumeLocked else ("READY" if adjustmentDone else "CALIBRATING...")
    cv2.putText(img, status, (450, 50),
                cv2.FONT_HERSHEY_COMPLEX, 0.7,
                (0, 255, 0) if volumeLocked else (0, 255, 255), 2)

    draw_gaussian_bar(img, volPer)
    cv2.putText(img, f'{int(volPer)} %', (40, 450),
                cv2.FONT_HERSHEY_COMPLEX, 1, (255, 255, 0), 2)

    cTime = time.time()
    fps   = 1 / (cTime - pTime)
    pTime = cTime
    cv2.putText(img, f'FPS: {int(fps)}', (40, 50),
                cv2.FONT_HERSHEY_COMPLEX, 1, (255, 255, 0), 2)

    cv2.imshow("Volume Control", img)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    if key == ord('r'):
        volumeLocked   = False
        adjustmentDone = False
        fistFrames     = 0
        frameCount     = 0
        prevPalmY      = [None, None]
        print("RESET — ready to adjust again")

cap.release()
cv2.destroyAllWindows()