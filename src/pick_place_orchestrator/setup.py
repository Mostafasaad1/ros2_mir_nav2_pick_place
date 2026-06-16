import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'pick_place_orchestrator'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='mox',
    maintainer_email='mostafa.saad.1tb@gmail.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'orchestrator_node = pick_place_orchestrator.orchestrator_node:main',
            'object_manager_node = pick_place_orchestrator.object_manager_node:main',
        ],
    },
)
