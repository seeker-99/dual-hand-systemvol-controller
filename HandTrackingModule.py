# -*- coding: utf-8 -*-
"""
Created on Sun Dec  7 15:01:45 2025

@author: SHUBHAM
"""

# -*- coding: utf-8 -*-
"""
Created on Sun Dec  7 12:50:02 2025

@author: SHUBHAM
"""

import cv2
import mediapipe as mp
import time


class handDetector():
    
    def __init__(self,mode=False, maxHands=2,detec_con=0.5, track_con=0.5):
        self.mode = mode
        self.maxHands = maxHands
        self.detec_con = detec_con
        self.track_con = track_con

        self.mpHands = mp.solutions.hands
        # ---- ONLY FIX (added model_complexity = 1) ----
        self.hands = self.mpHands.Hands(self.mode, self.maxHands, 1, self.detec_con, self.track_con)
        # ------------------------------------------------
        self.mpDraw = mp.solutions.drawing_utils

    def findHands(self, img, draw=True):
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results= self.hands.process(imgRGB)
        multiLms = self.results.multi_hand_landmarks

        if multiLms:
            for handLmarks in multiLms:
                if draw:
                    self.mpDraw.draw_landmarks(img,handLmarks,self.mpHands.HAND_CONNECTIONS)
        return img
        
    
    def findPosition(self, img,handNo = 0, draw = True):
        lmList = []
        if self.results.multi_hand_landmarks:
            myHand = self.results.multi_hand_landmarks[handNo]
            for id, lm in  enumerate(myHand.landmark):
                h, w, c = img.shape
                cx, cy = int(lm.x*w), int(lm.y*h)
                print(id, cx,cy)
                lmList.append([id,cx,cy])
                        
                if draw:
                    cv2.circle(img,(cx,cy), 7, (255,0,255), cv2.FILLED)
        return lmList


def main():
    pTime = 0
    cTime = 0
    cap = cv2.VideoCapture(0)
    detector = handDetector()    
    while True:
        _, img = cap.read()
        img = detector.findHands(img)
        cTime = time.time()
        fps = 1/(cTime-pTime)
        pTime = cTime
        
        lmList= detector.findPosition(img)
        if len(lmList) != 0:
            print(lmList[4])
        
        cv2.putText(img,str(int(fps)) + "fps", (10,60), cv2.FONT_HERSHEY_COMPLEX, 2, (255,0,255), 3)
        cv2.imshow("Image:", img)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()            


if __name__ =="__main__":
    main()
