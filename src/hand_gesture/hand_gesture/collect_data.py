"""Record labelled landmark samples.  Run:  ros2 run hand_gesture collect_data --out gestures.csv
Press 0..N to START recording that gesture, SPACE to stop, q to quit."""
import argparse
import csv
import os

import cv2
import mediapipe as mp

from .features import extract_features, landmarks_to_array
from .gestures import GESTURES


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='gestures.csv')
    ap.add_argument('--camera', type=int, default=0)
    args = ap.parse_args()

    names = list(GESTURES)
    new = not os.path.exists(args.out)
    f = open(args.out, 'a', newline='')
    w = csv.writer(f)
    if new:
        w.writerow(['label'] + [f'f{i}' for i in range(63)])

    hands = mp.solutions.hands.Hands(max_num_hands=1, model_complexity=0,
                                     min_detection_confidence=0.6,
                                     min_tracking_confidence=0.6)
    cap = cv2.VideoCapture(args.camera)
    current, counts = None, {n: 0 for n in names}
    while cap.isOpened():
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)
        res = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        if res.multi_hand_landmarks:
            lm = res.multi_hand_landmarks[0]
            mp.solutions.drawing_utils.draw_landmarks(
                frame, lm, mp.solutions.hands.HAND_CONNECTIONS)
            if current:
                label = res.multi_handedness[0].classification[0].label
                feats = extract_features(landmarks_to_array(lm), label)
                w.writerow([current] + feats.tolist())
                counts[current] += 1
        hud = ' '.join(f'{i}:{n}({counts[n]})' for i, n in enumerate(names))
        cv2.putText(frame, hud, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        cv2.putText(frame, f'REC: {current}' if current else 'idle (press digit)',
                    (10, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                    (0, 0, 255) if current else (200, 200, 200), 2)
        cv2.imshow('collect', frame)
        k = cv2.waitKey(1) & 0xFF
        if k == ord('q'):
            break
        if k == ord(' '):
            current = None
        elif ord('0') <= k <= ord('9') and k - ord('0') < len(names):
            current = names[k - ord('0')]
    f.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
