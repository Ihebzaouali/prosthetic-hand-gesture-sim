"""Gesture -> finger closure fraction (0 = open, 1 = fully closed).

ASSUMPTION: j1..j5 = thumb, index, middle, ring, pinky. Edit if your order differs.
"""
JOINTS = ['j1', 'j2', 'j3', 'j4', 'j5']
# Your "closed" command (fully closed hand)
CLOSED = [-0.915, -1.308, -1.221, -1.221, -1.395]

GESTURES = {
    'open':      [0, 0, 0, 0, 0],
    'fist':      [1, 1, 1, 1, 1],
    'point':     [1, 0, 1, 1, 1],
    'peace':     [1, 0, 0, 1, 1],
    'thumbs_up': [0, 1, 1, 1, 1],
    'pinch':     [0.7, 0.7, 0, 0, 0],
    'iloveyou':  [0, 0, 1, 1, 0],
}

# Google pretrained Gesture Recognizer classes -> our gestures (others are ignored)
GOOGLE_MAP = {
    'Open_Palm': 'open',
    'Closed_Fist': 'fist',
    'Pointing_Up': 'point',
    'Victory': 'peace',
    'Thumb_Up': 'thumbs_up',
    'ILoveYou': 'iloveyou',
}


def to_positions(name):
    return [f * c for f, c in zip(GESTURES[name], CLOSED)]
