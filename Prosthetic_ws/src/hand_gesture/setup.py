from setuptools import setup

package_name = 'hand_gesture'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    entry_points={
        'console_scripts': [
            'collect_data = hand_gesture.collect_data:main',
            'train = hand_gesture.train:main',
            'gesture_control = hand_gesture.gesture_control_node:main',
        ],
    },
)
