import os
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (AppendEnvironmentVariable, IncludeLaunchDescription,
                            SetEnvironmentVariable)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    share = get_package_share_directory('prosthetic_hand')
    with open(os.path.join(share, 'urdf', 'main7.urdf')) as f:
        description = f.read()

    # The base is fixed to the world by world_joint in the URDF (arm axis -Y -> +Z).
    joints = ['j' + str(f) * n for f in range(1, 6) for n in (1, 2, 3)]
    # Coupled joints come from the <mimic> tags in the URDF (one servo per finger).
    mimic = {}
    for joint in ET.fromstring(description).findall('joint'):
        m = joint.find('mimic')
        if m is not None:
            mimic[joint.get('name')] = (
                f'<param name="mimic">{m.get("joint")}</param>'
                f'<param name="multiplier">{m.get("multiplier")}</param>')
    control = ''.join(
        f'<joint name="{j}">{mimic.get(j, "")}<command_interface name="position"/>'
        '<state_interface name="position"><param name="initial_value">0.0</param>'
        '</state_interface><state_interface name="velocity"/></joint>'
        for j in joints)
    extra = (
        '<ros2_control name="hand" type="system"><hardware>'
        '<plugin>gz_ros2_control/GazeboSimSystem</plugin></hardware>'
        + control + '</ros2_control>'
        '<gazebo><plugin filename="gz_ros2_control-system" '
        'name="gz_ros2_control::GazeboSimROS2ControlPlugin">'
        f'<parameters>{os.path.join(share, "config", "controllers.yaml")}</parameters>'
        '</plugin></gazebo></robot>')
    sim_description = description.replace('</robot>', extra)

    gz_launch = os.path.join(
        get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')

    return LaunchDescription([
        # Run Gazebo's rendering on the NVIDIA GPU (PRIME render offload).
        SetEnvironmentVariable('__NV_PRIME_RENDER_OFFLOAD', '1'),
        SetEnvironmentVariable('__GLX_VENDOR_LIBRARY_NAME', 'nvidia'),
        SetEnvironmentVariable('__VK_LAYER_NV_optimus', 'NVIDIA_only'),
        # Lets Gazebo resolve package://prosthetic_hand/... mesh paths.
        AppendEnvironmentVariable('IGN_GAZEBO_RESOURCE_PATH', os.path.dirname(share)),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz_launch),
            launch_arguments={'gz_args': '-r empty.sdf'}.items()),
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': sim_description, 'use_sim_time': True}]),
        # Gazebo clock -> ROS, needed because of use_sim_time.
        Node(package='ros_gz_bridge', executable='parameter_bridge',
             arguments=['/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock'],
             output='screen'),
        Node(package='ros_gz_sim', executable='create',
             arguments=['-name', 'main7', '-string', sim_description],
             output='screen'),
        # Controllers hold the fingers in place against gravity.
        Node(package='controller_manager', executable='spawner',
             arguments=['joint_state_broadcaster']),
        Node(package='controller_manager', executable='spawner',
             arguments=['hand_controller']),
    ])
