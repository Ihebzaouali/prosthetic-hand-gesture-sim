from collections import Counter, deque

import cv2
import mediapipe as mp
import rclpy
from rclpy.duration import Duration
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from .gestures import GESTURES, GOOGLE_MAP, JOINTS, to_positions


class GestureControl(Node):
    def __init__(self):
        super().__init__('gesture_control')
        self.declare_parameter('backend', 'google')   # 'google' (pretrained) | 'custom'
        self.declare_parameter('task_model', 'gesture_recognizer.task')  # google backend
        self.declare_parameter('model', 'gesture_model.joblib')          # custom backend
        self.declare_parameter('camera', 0)
        self.declare_parameter('move_time', 1.0)     # s, time_from_start of each command
        self.declare_parameter('min_conf', 0.6)      # reject low-confidence predictions
        self.declare_parameter('window', 7)          # smoothing window (frames)
        self.declare_parameter('votes', 5)           # votes needed inside the window
        self.declare_parameter('min_interval', 0.4)  # s between two commands
        self.declare_parameter('show', True)
        self.declare_parameter('dry_run', False)     # log instead of publish

        g = self.get_parameter
        self.backend = g('backend').value
        self.move_time = g('move_time').value
        self.min_conf = g('min_conf').value
        self.votes = g('votes').value
        self.min_interval = g('min_interval').value
        self.show = g('show').value
        self.dry = g('dry_run').value
        self.hist = deque(maxlen=g('window').value)
        self.current = None
        self.last_cmd = self.get_clock().now()
        self.t0 = self.get_clock().now()

        if self.backend == 'google':
            from mediapipe.tasks import python as mp_tasks
            from mediapipe.tasks.python import vision
            opts = vision.GestureRecognizerOptions(
                base_options=mp_tasks.BaseOptions(
                    model_asset_path=g('task_model').value),
                running_mode=vision.RunningMode.VIDEO, num_hands=1,
                min_hand_detection_confidence=0.6,
                min_tracking_confidence=0.6)
            self.rec = vision.GestureRecognizer.create_from_options(opts)
        else:
            import joblib
            self.model = joblib.load(g('model').value)
            self.hands = mp.solutions.hands.Hands(
                max_num_hands=1, model_complexity=0,
                min_detection_confidence=0.6, min_tracking_confidence=0.6)

        self.pub = self.create_publisher(
            JointTrajectory, '/hand_controller/joint_trajectory', 10)
        self.cap = cv2.VideoCapture(g('camera').value)
        self.create_timer(1 / 30.0, self.step)
        self.get_logger().info(f'ready (backend={self.backend})')

    # ---- backends: return (gesture_name | None, confidence, [(x, y), ...]) ----
    def predict_google(self, rgb):
        ts = int((self.get_clock().now() - self.t0).nanoseconds * 1e-6)
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        res = self.rec.recognize_for_video(img, ts)
        if not res.hand_landmarks:
            return 'nohand', 0.0, []
        pts = [(p.x, p.y) for p in res.hand_landmarks[0]]
        if not res.gestures:
            return None, 0.0, pts
        cat = res.gestures[0][0]
        return GOOGLE_MAP.get(cat.category_name), cat.score, pts

    def predict_custom(self, rgb):
        from .features import extract_features, landmarks_to_array
        res = self.hands.process(rgb)
        if not res.multi_hand_landmarks:
            return 'nohand', 0.0, []
        lm = res.multi_hand_landmarks[0]
        label = res.multi_handedness[0].classification[0].label
        x = extract_features(landmarks_to_array(lm), label).reshape(1, -1)
        proba = self.model.predict_proba(x)[0]
        i = proba.argmax()
        return self.model.classes_[i], proba[i], [(p.x, p.y) for p in lm.landmark]

    def send(self, name):
        if self.dry:
            self.get_logger().info(f'-> {name}: {to_positions(name)}')
            return
        pt = JointTrajectoryPoint()
        pt.positions = to_positions(name)
        pt.time_from_start = Duration(seconds=self.move_time).to_msg()
        msg = JointTrajectory()
        msg.joint_names = JOINTS
        msg.points = [pt]
        self.pub.publish(msg)
        self.get_logger().info(f'gesture: {name}')

    def step(self):
        ok, frame = self.cap.read()
        if not ok:
            return
        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pred, conf, pts = (self.predict_google(rgb) if self.backend == 'google'
                           else self.predict_custom(rgb))

        text = 'no hand'
        # no hand -> keep the last pose (safe default); history is not updated
        if pred != 'nohand':
            valid = pred in GESTURES and conf >= self.min_conf
            self.hist.append(pred if valid else None)
            text = f'{pred} {conf:.2f}'
            top, n = Counter(self.hist).most_common(1)[0]
            now = self.get_clock().now()
            if (top is not None and n >= self.votes and top != self.current
                    and (now - self.last_cmd).nanoseconds * 1e-9 >= self.min_interval):
                self.send(top)
                self.current, self.last_cmd = top, now

        if self.show:
            h, w = frame.shape[:2]
            for x, y in pts:
                cv2.circle(frame, (int(x * w), int(y * h)), 3, (0, 255, 0), -1)
            cv2.putText(frame, f'{text} | cmd: {self.current}', (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imshow('gesture_control', frame)
            cv2.waitKey(1)


def main():
    rclpy.init()
    node = GestureControl()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.cap.release()
    cv2.destroyAllWindows()
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
