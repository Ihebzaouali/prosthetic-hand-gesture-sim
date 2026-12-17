import numpy as np


def landmarks_to_array(hand_landmarks):
    return np.array([[p.x, p.y, p.z] for p in hand_landmarks.landmark], dtype=np.float32)


def extract_features(pts, label=None):
    """21x3 MediaPipe landmarks -> 63-d vector invariant to position, scale,
    in-plane rotation and handedness (left hands are mirrored to right)."""
    pts = pts.copy()
    if label == 'Left':
        pts[:, 0] *= -1
    pts -= pts[0]                                  # wrist at origin
    vx, vy = pts[9, 0], pts[9, 1]                  # wrist -> middle-finger MCP
    ang = np.arctan2(vx, -vy)                      # angle from "up"
    c, s = np.cos(ang), np.sin(ang)
    x, y = pts[:, 0].copy(), pts[:, 1].copy()
    pts[:, 0] = c * x + s * y                      # rotate so the hand points up
    pts[:, 1] = -s * x + c * y
    pts /= (np.hypot(vx, vy) + 1e-6)               # scale by palm size
    return pts.flatten()
