// SPDX-License-Identifier: Apache-2.0

#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <string>

#include "gtest/gtest.h"
#include "rclcpp/rclcpp.hpp"
#include "turtlebot3_manipulation_hardware/opencr_control_table.hpp"
#include "turtlebot3_manipulation_hardware/turtlebot3_manipulation_system.hpp"

namespace robotis
{
namespace turtlebot3_manipulation_hardware
{
namespace
{
std::array<uint8_t, CONTROL_TABLE_SIZE> registers{};
const auto & table = opencr_control_table;

template<typename T>
void put(std::size_t address, T value)
{
  std::memcpy(registers.data() + address, &value, sizeof(value));
}

int32_t goal(std::size_t address)
{
  int32_t value;
  std::memcpy(&value, registers.data() + address, sizeof(value));
  return value;
}

hardware_interface::HardwareComponentParams robot()
{
  hardware_interface::HardwareComponentParams params{};
  params.clock = std::make_shared<rclcpp::Clock>();
  auto & info = params.hardware_info;
  info.name = "test_opencr";
  info.type = "system";
  info.is_async = false;
  info.hardware_parameters = {
    {"opencr_id", "200"}, {"opencr_usb_port", "test"}, {"opencr_baud_rate", "1000000"},
    {"dxl_joints_profile_acceleration", "100"}, {"dxl_joints_profile_velocity", "500"},
    {"dxl_gripper_profile_acceleration", "20"}, {"dxl_gripper_profile_velocity", "200"}};
  const auto interface = [](const char * name) {
      hardware_interface::InterfaceInfo result{};
      result.name = name;
      return result;
    };
  for (auto name : {"wheel_left_joint", "wheel_right_joint", "joint1", "joint2", "joint3",
    "joint4", "gripper_left_joint", "gripper_right_joint"})
  {
    hardware_interface::ComponentInfo joint{};
    joint.name = name;
    joint.type = "joint";
    joint.state_interfaces = {interface("position"), interface("velocity")};
    if (joint.name != "gripper_right_joint") {
      joint.command_interfaces = {interface(info.joints.size() < 2 ? "velocity" : "position")};
    }
    info.joints.push_back(joint);
  }
  hardware_interface::ComponentInfo imu{}, battery{};
  imu.name = "imu";
  battery.name = "battery";
  imu.type = battery.type = "sensor";
  for (auto name : {"orientation.x", "orientation.y", "orientation.z", "orientation.w",
    "angular_velocity.x", "angular_velocity.y", "angular_velocity.z",
    "linear_acceleration.x", "linear_acceleration.y", "linear_acceleration.z"})
  {
    imu.state_interfaces.push_back(interface(name));
  }
  for (auto name : {"voltage", "percentage", "design_capacity", "present"}) {
    battery.state_interfaces.push_back(interface(name));
  }
  info.sensors = {imu, battery};
  return params;
}

class OpenCRTest : public testing::Test
{
public:
  static void SetUpTestSuite() {rclcpp::init(0, nullptr);}
  static void TearDownTestSuite() {rclcpp::shutdown();}
};
}  // namespace

// This target replaces only the USB transport. No port is ever opened.
DynamixelSDKWrapper::DynamixelSDKWrapper(const uint8_t & id)
: packet_handler_(nullptr), id_(id) {}
DynamixelSDKWrapper::~DynamixelSDKWrapper() = default;
bool DynamixelSDKWrapper::open_port(const std::string & port) {return port == "test";}
bool DynamixelSDKWrapper::set_baud_rate(const uint32_t &) {return true;}
uint16_t DynamixelSDKWrapper::ping() {return id_;}
uint8_t DynamixelSDKWrapper::read_byte(const uint16_t & address) {return registers.at(address);}

bool DynamixelSDKWrapper::read(const uint16_t & address, const uint16_t & n, uint8_t * data)
{
  if (address + n > CONTROL_TABLE_SIZE) {return false;}
  std::memcpy(data, registers.data() + address, n);
  return true;
}

bool DynamixelSDKWrapper::write(const uint16_t & address, const uint16_t & n, uint8_t * data)
{
  if (address + n > CONTROL_TABLE_SIZE) {return false;}
  std::memcpy(registers.data() + address, data, n);
  return true;
}

bool DynamixelSDKWrapper::write_byte(const uint16_t & address, uint8_t data)
{
  registers.at(address) = data;
  return true;
}

TEST_F(OpenCRTest, rejects_incomplete_sensor_layout)
{
  auto params = robot();
  params.hardware_info.sensors.pop_back();
  TurtleBot3ManipulationSystemHardware hw;
  EXPECT_EQ(hw.init(params), hardware_interface::CallbackReturn::ERROR);
}

TEST_F(OpenCRTest, holds_pose_then_forwards_wheel_arm_and_gripper_commands)
{
  using hardware_interface::CallbackReturn;
  using hardware_interface::return_type;
  registers.fill(0);
  registers[table.connect_manipulator.address] = registers[table.connect_wheels.address] = 1;
  const std::array<int32_t, 5> ticks = {2304, 1792, 2560, 1920, 2176};
  for (std::size_t i = 0; i < ticks.size(); ++i) {
    put(table.present_position_joint_1.address + i * sizeof(int32_t), ticks[i]);
  }
  put(table.battery_voltage.address, int32_t{1234});
  put(table.imu_orientation_w.address, 1.0f);

  TurtleBot3ManipulationSystemHardware hw;
  ASSERT_EQ(hw.init(robot()), CallbackReturn::SUCCESS);
  ASSERT_EQ(hw.on_export_state_interfaces().size(), 30u);
  ASSERT_EQ(hw.on_export_command_interfaces().size(), 7u);
  const rclcpp_lifecycle::State state;
  ASSERT_EQ(hw.on_configure(state), CallbackReturn::SUCCESS);
  ASSERT_EQ(hw.on_activate(state), CallbackReturn::SUCCESS);
  const rclcpp::Time now(0);
  const auto period = rclcpp::Duration::from_seconds(0.02);
  ASSERT_EQ(hw.read(now, period), return_type::OK);
  EXPECT_DOUBLE_EQ(hw.get_state("imu/orientation.w"), 1.0);
  EXPECT_DOUBLE_EQ(hw.get_state("battery/voltage"), 12.34);
  EXPECT_DOUBLE_EQ(hw.get_state("joint1/position"), M_PI / 8);
  EXPECT_DOUBLE_EQ(hw.get_state("gripper_right_joint/position"),
    hw.get_state("gripper_left_joint/position"));

  ASSERT_EQ(hw.write(now, period), return_type::OK);
  EXPECT_EQ(goal(table.cmd_velocity_linear_x.address), 0);
  EXPECT_EQ(goal(table.cmd_velocity_angular_z.address), 0);
  for (std::size_t i = 0; i < ticks.size(); ++i) {
    EXPECT_NEAR(goal(table.goal_position_joint_1.address + i * sizeof(int32_t)), ticks[i], 1);
  }

  hw.set_command("wheel_left_joint/velocity", 2.0);
  hw.set_command("wheel_right_joint/velocity", 2.0);
  hw.set_command("joint1/position", M_PI / 4);
  hw.set_command("gripper_left_joint/position", 0.015 * M_PI / 8);
  ASSERT_EQ(hw.write(now, period), return_type::OK);
  EXPECT_EQ(goal(table.cmd_velocity_linear_x.address), 6);
  EXPECT_EQ(goal(table.cmd_velocity_angular_z.address), 0);
  EXPECT_NEAR(goal(table.goal_position_joint_1.address), 2560, 1);
  EXPECT_NEAR(goal(table.goal_position_gripper.address), 1792, 1);
  ASSERT_EQ(hw.on_deactivate(state), CallbackReturn::SUCCESS);
  EXPECT_EQ(goal(table.cmd_velocity_linear_x.address), 0);
}
}  // namespace turtlebot3_manipulation_hardware
}  // namespace robotis
