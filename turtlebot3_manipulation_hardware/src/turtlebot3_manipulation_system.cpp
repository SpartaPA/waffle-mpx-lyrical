// Copyright 2022 ROBOTIS CO., LTD.
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.
//
// Author: Darby Lim

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <memory>
#include <vector>

#include "hardware_interface/types/hardware_interface_type_values.hpp"
#include "rclcpp/rclcpp.hpp"

#include "turtlebot3_manipulation_hardware/turtlebot3_manipulation_system.hpp"

namespace robotis
{
namespace turtlebot3_manipulation_hardware
{
auto logger = rclcpp::get_logger("turtlebot3_manipulation");
hardware_interface::CallbackReturn TurtleBot3ManipulationSystemHardware::on_init(
  const hardware_interface::HardwareComponentInterfaceParams & params)
{
  if (
    hardware_interface::SystemInterface::on_init(params) !=
    hardware_interface::CallbackReturn::SUCCESS)
  {
    return hardware_interface::CallbackReturn::ERROR;
  }

  // OpenCR packs two wheels, four arm joints, two fingers, the IMU and the battery.
  // Validate the layout before opening a serial port or indexing the feedback arrays.
  if (info_.joints.size() != position_names_.size() || info_.sensors.size() != 2 ||
    info_.sensors[0].state_interfaces.size() != 10 ||
    info_.sensors[1].state_interfaces.size() != 4)
  {
    RCLCPP_ERROR(logger, "Expected 8 joints, 10 IMU states and 4 battery states");
    return hardware_interface::CallbackReturn::ERROR;
  }
  for (std::size_t i = 0; i < info_.joints.size(); ++i) {
    const auto & joint = info_.joints[i];
    const auto has_state = [&joint](const char * name) {
        return std::any_of(
          joint.state_interfaces.begin(), joint.state_interfaces.end(),
          [name](const auto & state) {return state.name == name;});
      };
    const auto command = i < 2 ?
      hardware_interface::HW_IF_VELOCITY : hardware_interface::HW_IF_POSITION;
    if (!has_state(hardware_interface::HW_IF_POSITION) ||
      !has_state(hardware_interface::HW_IF_VELOCITY) ||
      joint.command_interfaces.size() != (i == 7 ? 0u : 1u) ||
      (i != 7 && joint.command_interfaces.front().name != command))
    {
      RCLCPP_ERROR(logger, "Invalid OpenCR interfaces for %s", joint.name.c_str());
      return hardware_interface::CallbackReturn::ERROR;
    }
    position_names_[i] = joint.name + "/" + hardware_interface::HW_IF_POSITION;
    velocity_names_[i] = joint.name + "/" + hardware_interface::HW_IF_VELOCITY;
  }
  sensor_names_.clear();
  for (const auto & sensor : info_.sensors) {
    for (const auto & interface : sensor.state_interfaces) {
      sensor_names_.push_back(sensor.name + "/" + interface.name);
    }
  }

  id_ = stoi(info_.hardware_parameters["opencr_id"]);
  usb_port_ = info_.hardware_parameters["opencr_usb_port"];
  baud_rate_ = stoi(info_.hardware_parameters["opencr_baud_rate"]);
  heartbeat_ = 0;

  joints_acceleration_[0] = stoi(info_.hardware_parameters["dxl_joints_profile_acceleration"]);
  joints_acceleration_[1] = stoi(info_.hardware_parameters["dxl_joints_profile_acceleration"]);
  joints_acceleration_[2] = stoi(info_.hardware_parameters["dxl_joints_profile_acceleration"]);
  joints_acceleration_[3] = stoi(info_.hardware_parameters["dxl_joints_profile_acceleration"]);

  joints_velocity_[0] = stoi(info_.hardware_parameters["dxl_joints_profile_velocity"]);
  joints_velocity_[1] = stoi(info_.hardware_parameters["dxl_joints_profile_velocity"]);
  joints_velocity_[2] = stoi(info_.hardware_parameters["dxl_joints_profile_velocity"]);
  joints_velocity_[3] = stoi(info_.hardware_parameters["dxl_joints_profile_velocity"]);

  gripper_acceleration_ = stoi(info_.hardware_parameters["dxl_gripper_profile_acceleration"]);
  gripper_velocity_ = stoi(info_.hardware_parameters["dxl_gripper_profile_velocity"]);

  opencr_ = std::make_unique<OpenCR>(id_);
  if (opencr_->open_port(usb_port_)) {
    RCLCPP_INFO(logger, "Succeeded to open port");
  } else {
    RCLCPP_FATAL(logger, "Failed to open port");
    return hardware_interface::CallbackReturn::ERROR;
  }

  if (opencr_->set_baud_rate(baud_rate_)) {
    RCLCPP_INFO(logger, "Succeeded to set baudrate");
  } else {
    RCLCPP_FATAL(logger, "Failed to set baudrate");
    return hardware_interface::CallbackReturn::ERROR;
  }

  int32_t model_number = opencr_->ping();
  RCLCPP_INFO(logger, "OpenCR Model Number %d", model_number);

  if (opencr_->is_connect_manipulator()) {
    RCLCPP_INFO(logger, "Connected manipulator");
  } else {
    RCLCPP_FATAL(logger, "Not connected manipulator");
    return hardware_interface::CallbackReturn::ERROR;
  }

  if (opencr_->is_connect_wheels()) {
    RCLCPP_INFO(logger, "Connected wheels");
  } else {
    RCLCPP_FATAL(logger, "Not connected wheels");
    return hardware_interface::CallbackReturn::ERROR;
  }

  dxl_wheel_commands_.resize(2, 0.0);

  dxl_joint_commands_.resize(4, 0.0);
  dxl_joint_commands_[0] = 0.0;
  dxl_joint_commands_[1] = -1.05;
  dxl_joint_commands_[2] = 1.05;
  dxl_joint_commands_[3] = 0.0;

  dxl_gripper_commands_.resize(2, 0.0);

  dxl_positions_.resize(info_.joints.size(), 0.0);
  dxl_velocities_.resize(info_.joints.size(), 0.0);

  opencr_sensor_states_.resize(sensor_names_.size(), 0.0);

  return hardware_interface::CallbackReturn::SUCCESS;
}

void TurtleBot3ManipulationSystemHardware::publish_states()
{
  for (std::size_t i = 0; i < info_.joints.size(); ++i) {
    set_state(position_names_[i], dxl_positions_[i]);
    set_state(velocity_names_[i], dxl_velocities_[i]);
  }
  for (std::size_t i = 0; i < sensor_names_.size(); ++i) {
    set_state(sensor_names_[i], opencr_sensor_states_[i]);
  }
}

void TurtleBot3ManipulationSystemHardware::push_commands()
{
  for (std::size_t i = 0; i < 2; i++) {
    set_command(velocity_names_[i], dxl_wheel_commands_[i]);
  }
  for (std::size_t i = 0; i < 4; i++) {
    set_command(position_names_[i + 2], dxl_joint_commands_[i]);
  }
  set_command(position_names_[6], dxl_gripper_commands_[0]);
}

void TurtleBot3ManipulationSystemHardware::pull_commands()
{
  for (std::size_t i = 0; i < 2; i++) {
    dxl_wheel_commands_[i] = get_command(velocity_names_[i]);
  }
  for (std::size_t i = 0; i < 4; i++) {
    dxl_joint_commands_[i] = get_command(position_names_[i + 2]);
  }
  dxl_gripper_commands_[0] = get_command(position_names_[6]);
}

hardware_interface::CallbackReturn TurtleBot3ManipulationSystemHardware::on_activate(
  const rclcpp_lifecycle::State & /*previous_state*/)
{
  RCLCPP_INFO(logger, "Ready for start");
  opencr_->send_heartbeat(heartbeat_++);

  RCLCPP_INFO(logger, "Wait for IMU re-calibration");
  opencr_->imu_recalibration();
  rclcpp::sleep_for(std::chrono::seconds(3));

  if (!opencr_->read_all()) {
    return hardware_interface::CallbackReturn::ERROR;
  }
  const auto positions = opencr_->get_joint_positions();
  std::copy_n(positions.begin(), 4, dxl_joint_commands_.begin());
  dxl_gripper_commands_[0] = opencr_->get_gripper_position();
  std::fill(dxl_wheel_commands_.begin(), dxl_wheel_commands_.end(), 0.0);
  // Seed every command before torque-on so the first write preserves the measured pose.
  push_commands();
  RCLCPP_INFO(logger, "Joints and wheels torque ON");
  if (!opencr_->set_wheel_velocities(dxl_wheel_commands_) ||
      !opencr_->set_joint_positions(dxl_joint_commands_) ||
      !opencr_->set_gripper_position(dxl_gripper_commands_[0]) ||
      !opencr_->joints_torque(opencr::ON) || !opencr_->wheels_torque(opencr::ON)) {
    opencr_->wheels_torque(opencr::OFF);
    opencr_->joints_torque(opencr::OFF);
    return hardware_interface::CallbackReturn::ERROR;
  }
  active_ = true;

  opencr_->send_heartbeat(heartbeat_++);
  RCLCPP_INFO(logger, "Set profile acceleration and velocity to joints");
  opencr_->set_joint_profile_acceleration(joints_acceleration_);
  opencr_->set_joint_profile_velocity(joints_velocity_);

  RCLCPP_INFO(logger, "Set profile acceleration and velocity to gripper");
  opencr_->set_gripper_profile_acceleration(gripper_acceleration_);
  opencr_->set_gripper_profile_velocity(gripper_velocity_);

  RCLCPP_INFO(logger, "Set goal current value to gripper");
  opencr_->set_gripper_current();

  RCLCPP_INFO(logger, "System starting");
  opencr_->play_sound(opencr::SOUND::ASCENDING);

  return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::CallbackReturn TurtleBot3ManipulationSystemHardware::on_deactivate(
  const rclcpp_lifecycle::State & /*previous_state*/)
{
  if (!active_) {
    return hardware_interface::CallbackReturn::SUCCESS;
  }
  RCLCPP_INFO(logger, "Ready for stop");
  opencr_->set_wheel_velocities({0.0, 0.0});
  opencr_->wheels_torque(opencr::OFF);
  opencr_->joints_torque(opencr::OFF);
  opencr_->play_sound(opencr::SOUND::DESCENDING);

  active_ = false;
  RCLCPP_INFO(logger, "System stopped");

  return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::CallbackReturn TurtleBot3ManipulationSystemHardware::on_error(
  const rclcpp_lifecycle::State & state)
{
  return on_deactivate(state);
}

hardware_interface::return_type TurtleBot3ManipulationSystemHardware::read(
  const rclcpp::Time & /*time*/, const rclcpp::Duration & /*period*/)
{
  RCLCPP_INFO_ONCE(logger, "Start to read wheels and manipulator states");

  if (opencr_->read_all() == false) {
    RCLCPP_ERROR(logger, "OpenCR feedback lost");
    return hardware_interface::return_type::ERROR;
  }

  const auto wheel_positions = opencr_->get_wheel_positions();
  const auto wheel_velocities = opencr_->get_wheel_velocities();
  const auto arm_positions = opencr_->get_joint_positions();
  const auto arm_velocities = opencr_->get_joint_velocities();
  std::copy(wheel_positions.begin(), wheel_positions.end(), dxl_positions_.begin());
  std::copy(wheel_velocities.begin(), wheel_velocities.end(), dxl_velocities_.begin());
  std::copy(arm_positions.begin(), arm_positions.end(), dxl_positions_.begin() + 2);
  std::copy(arm_velocities.begin(), arm_velocities.end(), dxl_velocities_.begin() + 2);

  dxl_positions_[6] = opencr_->get_gripper_position();
  dxl_velocities_[6] = opencr_->get_gripper_velocity();

  dxl_positions_[7] = opencr_->get_gripper_position();
  dxl_velocities_[7] = opencr_->get_gripper_velocity();

  opencr_sensor_states_[0] = opencr_->get_imu().orientation.x;
  opencr_sensor_states_[1] = opencr_->get_imu().orientation.y;
  opencr_sensor_states_[2] = opencr_->get_imu().orientation.z;
  opencr_sensor_states_[3] = opencr_->get_imu().orientation.w;

  opencr_sensor_states_[4] = opencr_->get_imu().angular_velocity.x;
  opencr_sensor_states_[5] = opencr_->get_imu().angular_velocity.y;
  opencr_sensor_states_[6] = opencr_->get_imu().angular_velocity.z;

  opencr_sensor_states_[7] = opencr_->get_imu().linear_acceleration.x;
  opencr_sensor_states_[8] = opencr_->get_imu().linear_acceleration.y;
  opencr_sensor_states_[9] = opencr_->get_imu().linear_acceleration.z;

  opencr_sensor_states_[10] = opencr_->get_battery().voltage;
  opencr_sensor_states_[11] = opencr_->get_battery().percentage;
  opencr_sensor_states_[12] = opencr_->get_battery().design_capacity;
  opencr_sensor_states_[13] = opencr_->get_battery().present;

  publish_states();

  return hardware_interface::return_type::OK;
}

hardware_interface::return_type TurtleBot3ManipulationSystemHardware::write(
  const rclcpp::Time & /*time*/, const rclcpp::Duration & /*period*/)
{
  RCLCPP_INFO_ONCE(logger, "Start to write wheels and manipulator commands");
  pull_commands();
  opencr_->send_heartbeat(heartbeat_++);

  if (opencr_->set_wheel_velocities(dxl_wheel_commands_) == false) {
    RCLCPP_ERROR(logger, "Can't control wheels");
    return hardware_interface::return_type::ERROR;
  }

  if (opencr_->set_joint_positions(dxl_joint_commands_) == false) {
    RCLCPP_ERROR(logger, "Can't control joints");
    return hardware_interface::return_type::ERROR;
  }

  if (opencr_->set_gripper_position(dxl_gripper_commands_[0]) == false) {
    RCLCPP_ERROR(logger, "Can't control gripper");
    return hardware_interface::return_type::ERROR;
  }

  return hardware_interface::return_type::OK;
}
}  // namespace turtlebot3_manipulation_hardware
}  // namespace robotis

#include "pluginlib/class_list_macros.hpp"
PLUGINLIB_EXPORT_CLASS(
  robotis::turtlebot3_manipulation_hardware::TurtleBot3ManipulationSystemHardware,
  hardware_interface::SystemInterface)
