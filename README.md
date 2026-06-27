# Livox Cartographer Mapping

This repository provides a ROS 2 Humble setup for generating a 2D occupancy grid map from a Livox LiDAR rosbag using Cartographer.

The final output is a Nav2-compatible map:

- .pgm
- .yaml

The mapping pipeline is:

```text
rosbag play
    ↓
/livox/lidar
    ↓
pointcloud_to_laserscan
    ↓
/scan
    ↓
cartographer_ros
    ↓
/map
    ↓
nav2_map_server map_saver_cli
    ↓
map.pgm + map.yaml
```

---

## 1. System Requirements

This setup assumes:

- Ubuntu 22.04
- ROS 2 Humble
- A rosbag containing Livox LiDAR data
- The rosbag contains at least:

```text
/livox/lidar
/tf
/tf_static
/odom
/imu/data
```

If your IMU topic is different, for example `/livox/imu`, you need to adjust the remapping in the launch file.

---

## 2. Install Cartographer and Required Packages

Source ROS 2 Humble:

```bash
source /opt/ros/humble/setup.bash
```

Install Cartographer:

```bash
sudo apt update
sudo apt install ros-humble-cartographer
sudo apt install ros-humble-cartographer-ros
```

Install the point cloud to laser scan converter:

```bash
sudo apt install ros-humble-pointcloud-to-laserscan
```

Install Nav2 map server for saving the generated occupancy map:

```bash
sudo apt install ros-humble-nav2-map-server
```

Install optional but useful tools:

```bash
sudo apt install ros-humble-tf2-tools
sudo apt install python3-colcon-common-extensions
```

Check whether Cartographer is installed:

```bash
ros2 pkg list | grep cartographer
```

Expected output should include:

```text
cartographer_ros
cartographer_ros_msgs
```

Check available Cartographer executables:

```bash
ros2 pkg executables cartographer_ros
```

Expected output should include:

```text
cartographer_ros cartographer_node
cartographer_ros cartographer_occupancy_grid_node
```

---

## 3. Create Workspace and Clone Repository

Create a ROS 2 workspace:

```bash
mkdir -p ~/livox2map_ws/src
cd ~/livox2map_ws/src
```

Clone the repository:

```bash
git clone https://github.com/putraaryawinata/livox_cartographer_mapping
```

The workspace should look like this:

```text
~/livox2map_ws
└── src
    └── livox_cartographer_mapping
        ├── config
        ├── launch
        ├── package.xml
        ├── setup.py
        └── ...
```

---

## 4. Build the Workspace

Move to the workspace root:

```bash
cd ~/livox2map_ws
```

Build the package:

```bash
colcon build --symlink-install
```

Source the workspace:

```bash
source install/setup.bash
```

Optional: add the workspace source command to `.bashrc`:

```bash
echo "source ~/livox2map_ws/install/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

Check whether the package is visible:

```bash
ros2 pkg list | grep livox_cartographer_mapping
```

Check whether the launch file is available:

```bash
ros2 launch livox_cartographer_mapping cartographer_livox.launch.py --show-args
```

---

## 5. Check Your Rosbag Topics

Before running mapping, inspect your rosbag:

```bash
ros2 bag info <your_bag_folder>
```

Example:

```bash
ros2 bag info ~/bags/livox_mapping_bag
```

Your rosbag should contain topics similar to:

```text
/livox/lidar
/imu/data
/odom
/tf
/tf_static
```

If your rosbag contains `/livox/imu` instead of `/imu/data`, you need to remap the IMU topic.

---

## 6. Run Mapping

Run the system using three terminals.

---

## Terminal 1: Run Cartographer

```bash
source /opt/ros/humble/setup.bash
source ~/livox2map_ws/install/setup.bash
cd ~/livox2map_ws
ros2 launch livox_cartographer_mapping cartographer_livox.launch.py
```

This should start:

```text
/cartographer_node
/cartographer_occupancy_grid_node
```

To check running nodes:

```bash
ros2 node list
```

Expected nodes:

```text
/cartographer_node
/cartographer_occupancy_grid_node
```

---

## Terminal 2: Convert Livox PointCloud2 to LaserScan

Cartographer 2D uses a `/scan` topic. Since Livox usually publishes `PointCloud2` on `/livox/lidar`, convert it to `LaserScan`.

```bash
source /opt/ros/humble/setup.bash
source ~/livox2map_ws/install/setup.bash
```

Run the converter:

```bash
ros2 run pointcloud_to_laserscan pointcloud_to_laserscan_node --ros-args \
  -r cloud_in:=/livox/lidar \
  -r scan:=/scan \
  -p target_frame:=base_link \
  -p transform_tolerance:=0.1 \
  -p min_height:=-0.2 \
  -p max_height:=0.3 \
  -p angle_min:=-3.14159 \
  -p angle_max:=3.14159 \
  -p angle_increment:=0.00436 \
  -p scan_time:=0.1 \
  -p range_min:=0.3 \
  -p range_max:=30.0 \
  -p use_inf:=true \
  -p inf_epsilon:=1.0
```

Check whether `/scan` is published:

```bash
ros2 topic echo /scan --once
```

If `/scan` is empty, check the frame of `/livox/lidar`:

```bash
ros2 topic echo /livox/lidar --once
```

Look for:

```text
header:
  frame_id: ...
```

Then make sure a valid TF exists between the Livox frame and `base_link`.

Example:

```bash
ros2 run tf2_ros tf2_echo base_link <livox_frame>
```

---

## Terminal 3: Play the Rosbag

```bash
source /opt/ros/humble/setup.bash
source ~/livox2map_ws/install/setup.bash
```

Play the rosbag with simulated time:

```bash
ros2 bag play <your_bag_folder> --clock
```

Example:

```bash
ros2 bag play ~/bags/livox_mapping_bag --clock
```

To play the bag more slowly:

```bash
ros2 bag play ~/bags/livox_mapping_bag --clock -r 0.5
```

To loop the bag:

```bash
ros2 bag play ~/bags/livox_mapping_bag --clock --loop
```

---

## 7. Check the Generated Map Topic

While the rosbag is playing, check whether Cartographer is publishing `/map`:

```bash
ros2 topic echo /map --once
```

Check available topics:

```bash
ros2 topic list
```

Expected important topics:

```text
/scan
/map
/tf
/tf_static
/odom
```

You can also visualize the mapping result in RViz2:

```bash
rviz2
```

Recommended RViz2 settings:

```text
Fixed Frame: map

Displays:
- Map
  - Topic: /map
- TF
- LaserScan
  - Topic: /scan
```

---

## 8. Save the Map as `.pgm` and `.yaml`

After Cartographer has built a good map, save it using Nav2 map saver.

Open a new terminal:

```bash
source /opt/ros/humble/setup.bash
source ~/livox2map_ws/install/setup.bash
```

Create a map output directory:

```bash
mkdir -p ~/livox2map_ws/maps
```

Save the map:

```bash
ros2 run nav2_map_server map_saver_cli -f ~/livox2map_ws/maps/livox_map
```

This will generate:

```text
~/livox2map_ws/maps/livox_map.pgm
~/livox2map_ws/maps/livox_map.yaml
```

Check the saved files:

```bash
ls ~/livox2map_ws/maps
```

Expected output:

```text
livox_map.pgm
livox_map.yaml
```

---

## 9. Use the Saved Map in Nav2

The generated map can be used directly with Nav2.

For simulation:

```bash
ros2 launch nav2_bringup bringup_launch.py \
  map:=~/livox2map_ws/maps/livox_map.yaml \
  use_sim_time:=true
```

For real robot navigation:

```bash
ros2 launch nav2_bringup bringup_launch.py \
  map:=~/livox2map_ws/maps/livox_map.yaml \
  use_sim_time:=false
```

---

## 10. Common Issues

---

### Launch File Not Found

Example error:

```text
file 'cartographer_livox.launch.py' was not found
```

This means the launch file was not installed into the package share directory.

Fix by rebuilding the package:

```bash
cd ~/livox2map_ws
rm -rf build/livox_cartographer_mapping install/livox_cartographer_mapping log
colcon build --symlink-install
source install/setup.bash
```

Also make sure `setup.py` installs the `launch/` and `config/` folders.

---

### `occupancy_grid_node` Not Found

Example error:

```text
executable 'occupancy_grid_node' not found
```

In ROS 2 Humble, the correct executable is usually:

```text
cartographer_occupancy_grid_node
```

Check with:

```bash
ros2 pkg executables cartographer_ros
```

The launch file should use:

```python
executable='cartographer_occupancy_grid_node'
```

not:

```python
executable='occupancy_grid_node'
```

---

### `/scan` Is Not Published

Check whether `/livox/lidar` exists:

```bash
ros2 topic list | grep livox
```

Check the message type:

```bash
ros2 topic info /livox/lidar
```

Expected type:

```text
sensor_msgs/msg/PointCloud2
```

Check whether the converter is running:

```bash
ros2 node list | grep pointcloud
```

Also make sure the TF transform exists between the Livox frame and `base_link`.

---

### `/map` Is Not Published

Check the required inputs:

```bash
ros2 topic echo /scan --once
ros2 topic echo /odom --once
ros2 topic echo /tf --once
ros2 topic echo /tf_static --once
```

Check whether Cartographer is running:

```bash
ros2 node list
```

Expected nodes:

```text
/cartographer_node
/cartographer_occupancy_grid_node
```

---

### TF Error Between LiDAR and `base_link`

Check your LiDAR frame:

```bash
ros2 topic echo /livox/lidar --once
```

Look at:

```text
header.frame_id
```

Then check the transform:

```bash
ros2 run tf2_ros tf2_echo base_link <livox_frame>
```

Example:

```bash
ros2 run tf2_ros tf2_echo base_link livox_frame
```

If no transform exists, publish a static transform between `base_link` and your Livox frame.

Example:

```bash
ros2 run tf2_ros static_transform_publisher \
  0 0 0.2 0 0 0 \
  base_link livox_frame
```

Adjust the translation and rotation according to your robot setup.

---

## 11. Final Output

After successful mapping, the final output should be:

```text
livox_map.pgm
livox_map.yaml
```

The files are saved in:

```text
~/livox2map_ws/maps/
```

The `.yaml` file is the map file that should be given to Nav2:

```text
~/livox2map_ws/maps/livox_map.yaml
```