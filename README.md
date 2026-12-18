<img width="1732" height="981" alt="demoo" src="https://github.com/user-attachments/assets/0457a0c6-4c97-46b2-a6bf-f73d20095413" /># Prosthetic Hand — Real-Time Gesture Control (ROS 2)

> 🔧 **Looking for the real-hardware version?** The Raspberry Pi implementation with the physical prosthetic arm is here: [prosthetic-hand-gesture-rpi](https://github.com/Ihebzaouali/prosthetic-hand-gesture-rpi).

Control a 5-actuator prosthetic hand with your own hand gestures, in real time, from a plain webcam.

```
Webcam → MediaPipe hand landmarks + gesture classification → smoothing → JointTrajectory → ros2_control → hand (Gazebo)
```

## Demo

▶️ **[Watch the full demo video](https://drive.google.com/file/d/1KH2jEf_21nCUeaKw3F3O11mBHJKMYekC/view?usp=sharing)**: webcam gestures controlling the simulated hand in Gazebo.

<img width="1732" height="981" alt="demoo" src="https://github.com/user-attachments/assets/ce9e59aa-ef75-48f3-8796-59ccd0475a4e" />


## Features

- **Simulation**: URDF/meshes of the hand, Gazebo + `ros2_control` setup, RViz visualization.
- **Real-time gesture recognition**: hand detection and tracking with MediaPipe, gesture classification with Google's pretrained Gesture Recognizer (no training data needed).
- **Optional custom classifier**: record your own gestures and train an MLP on normalized landmarks (rotation/scale/handedness invariant).
- **Safe command logic**: majority-vote smoothing, confidence threshold, rate limiting; the hand holds its last pose when no hand is visible.

## Repository layout

```
Prosthetic_ws/
└── src/
    ├── prosthetic_hand/        # robot description + simulation
    │   ├── urdf/main7.urdf     # 15 joints, 5 actuated (j1..j5), others are <mimic>
    │   ├── meshes/             # STL files
    │   ├── config/controllers.yaml   # joint_state_broadcaster + hand_controller (JTC)
    │   ├── launch/display.launch.py  # RViz + joint_state_publisher_gui
    │   ├── launch/gazebo.launch.py   # Gazebo + ros2_control controllers
    │   └── rviz/main7.rviz
    └── hand_gesture/           # gesture recognition → hand commands
        └── hand_gesture/
            ├── gesture_control_node.py   # main node
            ├── gestures.py               # gesture → finger closure mapping
            ├── features.py               # landmark normalization (custom backend)
            ├── collect_data.py           # record custom gestures (custom backend)
            └── train.py                  # train custom classifier (custom backend)
```

## Requirements

| | |
|---|---|
| OS | Ubuntu 22.04 |
| ROS 2 | Humble |
| Simulator | Gazebo Fortress (Ignition Gazebo 6, `ign gazebo`) via `ros_gz_sim` |
| Python | 3.10 |
| Hardware | A webcam (an NVIDIA GPU is optional, see [Troubleshooting](#troubleshooting)) |

### 1. ROS 2 and simulation packages

```bash
sudo apt update
sudo apt install \
  ros-humble-ros-gz-sim ros-humble-ros-gz-bridge ros-humble-gz-ros2-control \
  ros-humble-ros2-control ros-humble-ros2-controllers \
  ros-humble-controller-manager ros-humble-joint-state-broadcaster \
  ros-humble-joint-trajectory-controller \
  ros-humble-robot-state-publisher ros-humble-joint-state-publisher-gui \
  ros-humble-rviz2 python3-colcon-common-extensions python3-venv
```

`ros-humble-gz-ros2-control` provides the Gazebo ↔ `ros2_control` plugin used by `gazebo.launch.py`. Check the setup with:

```bash
ros2 pkg prefix gz_ros2_control   # should print /opt/ros/humble
ign gazebo --versions             # tested with 6.x (Fortress)
```

### 2. Python environment (gesture recognition)

Use a virtual environment that can still see the ROS 2 Python packages:

```bash
python3 -m venv --system-site-packages ~/venv_hand
source ~/venv_hand/bin/activate
pip install mediapipe "numpy<2"
```

`numpy<2` keeps compatibility with ROS 2 Humble's packages.
For the optional custom classifier also run: `pip install scikit-learn pandas joblib`
(and use `mediapipe==0.10.21`, since newer versions removed `mp.solutions` which the custom backend uses).

### 3. Pretrained gesture model

```bash
wget -O ~/gesture_recognizer.task \
  https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/latest/gesture_recognizer.task
```

## Build

```bash
git clone <your-repo-url> Prosthetic_ws
cd Prosthetic_ws

source ~/venv_hand/bin/activate
source /opt/ros/humble/setup.bash
colcon build
source install/setup.bash
```

> In every new terminal: activate the venv, then source ROS 2, then `source install/setup.bash`.

## Run

**Terminal 1 — simulation**

```bash
ros2 launch prosthetic_hand gazebo.launch.py
```

(Visualization only, without physics: `ros2 launch prosthetic_hand display.launch.py`.)

**Test the hand manually** (hand starts open):

```bash
# close
ros2 topic pub --once /hand_controller/joint_trajectory trajectory_msgs/msg/JointTrajectory \
"{joint_names: [j1, j2, j3, j4, j5],
  points: [{positions: [-0.915, -1.308, -1.221, -1.221, -1.395], time_from_start: {sec: 2}}]}"

# open
ros2 topic pub --once /hand_controller/joint_trajectory trajectory_msgs/msg/JointTrajectory \
"{joint_names: [j1, j2, j3, j4, j5],
  points: [{positions: [0.0, 0.0, 0.0, 0.0, 0.0], time_from_start: {sec: 2}}]}"
```

**Terminal 2 — gesture control**

Dry run first (prints the commands, does not move the hand):

```bash
python -m hand_gesture.gesture_control_node --ros-args \
  -p task_model:=$HOME/gesture_recognizer.task -p dry_run:=true
```

Then for real:

```bash
python -m hand_gesture.gesture_control_node --ros-args \
  -p task_model:=$HOME/gesture_recognizer.task
```

> `python -m` (inside the venv) is used instead of `ros2 run` because `ros2 run` launches the script with the system Python, which cannot see the venv packages.

## Gestures

Each gesture sets a closure per finger (0 = open, 1 = closed), multiplied by the fully closed pose
`[-0.915, -1.308, -1.221, -1.221, -1.395]`. Joint order is assumed to be thumb → pinky (`j1`..`j5`).

| Gesture (Google class) | Thumb | Index | Middle | Ring | Pinky |
|---|:-:|:-:|:-:|:-:|:-:|
| open (`Open_Palm`) | 0 | 0 | 0 | 0 | 0 |
| fist (`Closed_Fist`) | 1 | 1 | 1 | 1 | 1 |
| point (`Pointing_Up`) | 1 | 0 | 1 | 1 | 1 |
| peace (`Victory`) | 1 | 0 | 0 | 1 | 1 |
| thumbs up (`Thumb_Up`) | 0 | 1 | 1 | 1 | 1 |
| I love you (`ILoveYou`) | 0 | 0 | 1 | 1 | 0 |

Edit `src/hand_gesture/hand_gesture/gestures.py` to change or add gestures.

## Node parameters

| Parameter | Default | Description |
|---|---|---|
| `backend` | `google` | `google` (pretrained) or `custom` (your trained model) |
| `task_model` | `gesture_recognizer.task` | Path to the Google model file |
| `model` | `gesture_model.joblib` | Path to the custom model (custom backend) |
| `camera` | `0` | Camera index |
| `min_conf` | `0.6` | Minimum classifier confidence |
| `window` / `votes` | `7` / `5` | A gesture must win `votes` of the last `window` frames |
| `min_interval` | `0.4` | Minimum seconds between two commands |
| `move_time` | `1.0` | `time_from_start` of each command (seconds) |
| `show` | `true` | Show the camera window |
| `dry_run` | `false` | Log commands instead of publishing |

> **Keep `move_time` ≥ ~0.8 s.** Joints have `velocity="2.0"` in the URDF and the largest finger move is ≈1.4 rad;
> faster commands exceed the limit and the fingers stop following new commands.

## Custom gestures (optional)

```bash
pip install scikit-learn pandas joblib      # with mediapipe==0.10.21
python -m hand_gesture.collect_data --out ~/gestures.csv      # keys 0-5 start recording a class, SPACE stops, q quits
python -m hand_gesture.train --data ~/gestures.csv --out ~/gesture_model.joblib
python -m hand_gesture.gesture_control_node --ros-args -p backend:=custom -p model:=$HOME/gesture_model.joblib
```

Record several hundred frames per gesture over multiple sessions (lighting, distance, both hands).

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'mediapipe'` | Use `python -m hand_gesture.gesture_control_node ...` inside the venv (not `ros2 run`). |
| Fingers 2–5 stop responding after the first move | `move_time` too small (velocity limit). Use ≥ 1.0. |
| Gazebo fails to start / rendering errors | `gazebo.launch.py` sets NVIDIA PRIME render-offload variables. Remove the three `SetEnvironmentVariable` lines if you have no NVIDIA GPU. |
| Camera window error (`xcb` / Qt) | Run with `-p show:=false`, or `unset QT_QPA_PLATFORM_PLUGIN_PATH`. |
| Wrong camera | Try `-p camera:=1`. |
| Meshes not found in Gazebo | Rebuild and re-source the workspace; the launch file appends the install share path to `IGN_GAZEBO_RESOURCE_PATH`. |

## Roadmap

- Proportional (continuous) finger control from landmark curl angles
- Deployment on the physical prosthesis (microcontroller / servo interface)

## License

Add your license here (e.g. MIT).

