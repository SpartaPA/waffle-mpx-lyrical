// Copyright 2022 PickNik Inc.
//
// Redistribution and use in source and binary forms, with or without
// modification, are permitted provided that the following conditions are met:
//
//    * Redistributions of source code must retain the above copyright
//      notice, this list of conditions and the following disclaimer.
//
//    * Redistributions in binary form must reproduce the above copyright
//      notice, this list of conditions and the following disclaimer in the
//      documentation and/or other materials provided with the distribution.
//
//    * Neither the name of the PickNik Inc. nor the names of its
//      contributors may be used to endorse or promote products derived from
//      this software without specific prior written permission.
//
// THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
// AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
// IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
// ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE
// LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
// CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
// SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
// INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
// CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
// ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
// POSSIBILITY OF SUCH DAMAGE.

#include <chrono>
#include <cmath>
#include <string>
#include <unordered_map>
#include <vector>

#include <gtest/gtest.h>
#if __has_include(<hardware_interface/hardware_interface/version.h>)
#include <hardware_interface/hardware_interface/version.h>
#else
#include <hardware_interface/version.h>
#endif
#include <hardware_interface/resource_manager.hpp>
#include <rclcpp/executors/single_threaded_executor.hpp>
#include <rclcpp/node.hpp>
#include <topic_based_ros2_control/topic_based_system.hpp>
#include <rclcpp/utilities.hpp>
#include <rclcpp_lifecycle/state.hpp>
#include <ros2_control_test_assets/descriptions.hpp>

TEST(TestTopicBasedSystem, load_topic_based_system_2dof)
{
  const std::string hardware_system_2dof_standard_interfaces_with_topic_based =
      R"(
  <ros2_control name="TopicBasedSystem2dof" type="system">
    <hardware>
      <plugin>topic_based_ros2_control/TopicBasedSystem</plugin>
      <param name="joint_commands_topic">/topic_based_joint_commands</param>
      <param name="joint_states_topic">/topic_based_custom_joint_states</param>
    </hardware>
    <joint name="joint1">
      <command_interface name="position"/>
      <command_interface name="velocity"/>
      <state_interface name="position"/>
      <state_interface name="velocity"/>
    </joint>
    <joint name="joint2">
      <command_interface name="position"/>
      <command_interface name="velocity"/>
      <state_interface name="position"/>
      <state_interface name="velocity"/>
    </joint>
  </ros2_control>
)";
  auto urdf = ros2_control_test_assets::urdf_head + hardware_system_2dof_standard_interfaces_with_topic_based +
              ros2_control_test_assets::urdf_tail;
  auto node = std::make_shared<rclcpp::Node>("test_topic_based_system");

// The API of the RessourceManager has changed in hardware_interface 4.13.0
#if HARDWARE_INTERFACE_VERSION_GTE(4, 13, 0)
  ASSERT_NO_THROW(hardware_interface::ResourceManager rm(urdf, node->get_node_clock_interface(),
                                                         node->get_node_logging_interface(), false));
#else
  ASSERT_NO_THROW(hardware_interface::ResourceManager rm(urdf, true, false));
#endif
}

namespace
{
hardware_interface::HardwareComponentParams topic_params()
{
  hardware_interface::HardwareComponentParams params{};
  params.clock = std::make_shared<rclcpp::Clock>();
  auto& info = params.hardware_info;
  info.name = "test_topic_system";
  info.type = "system";
  info.is_async = false;
  hardware_interface::ComponentInfo joint{};
  joint.name = "joint1";
  hardware_interface::InterfaceInfo position{};
  position.name = "position";
  joint.command_interfaces.push_back(position);
  position.initial_value = "0.42";
  joint.state_interfaces.push_back(position);
  info.joints.push_back(joint);
  return params;
}
}  // namespace

TEST(TestTopicBasedSystem, rejects_unknown_interfaces_before_export)
{
  for (bool command : { true, false })
  {
    auto params = topic_params();
    auto& joint = params.hardware_info.joints.front();
    (command ? joint.command_interfaces : joint.state_interfaces).front().name = "unknown";
    topic_based_ros2_control::TopicBasedSystem system;
    EXPECT_EQ(system.init(params), hardware_interface::CallbackReturn::ERROR);
  }
}

TEST(TestTopicBasedSystem, initial_position_is_visible_to_the_controller_and_first_write)
{
  const auto params = topic_params();
  topic_based_ros2_control::TopicBasedSystem system;
  ASSERT_EQ(system.init(params), hardware_interface::CallbackReturn::SUCCESS);
  const auto states = system.on_export_state_interfaces();
  const auto commands = system.on_export_command_interfaces();
  ASSERT_EQ(states.size(), 1u);
  ASSERT_EQ(commands.size(), 1u);
  ASSERT_EQ(system.on_configure(rclcpp_lifecycle::State{}), hardware_interface::CallbackReturn::SUCCESS);
  const rclcpp::Time now(0);
  const auto period = rclcpp::Duration::from_seconds(0.02);
  ASSERT_EQ(system.read(now, period), hardware_interface::return_type::OK);
  EXPECT_DOUBLE_EQ(system.get_state("joint1/position"), 0.42);
  EXPECT_DOUBLE_EQ(system.get_command("joint1/position"), 0.42);
  ASSERT_EQ(system.write(now, period), hardware_interface::return_type::OK);

  // A controller update must reach the outgoing JointState topic without changing the measured state.
  auto node = std::make_shared<rclcpp::Node>("test_topic_commands");
  sensor_msgs::msg::JointState::SharedPtr received;
  auto subscription = node->create_subscription<sensor_msgs::msg::JointState>(
      "/robot_joint_commands", 1, [&](sensor_msgs::msg::JointState::SharedPtr msg) { received = msg; });
  ASSERT_TRUE(commands.front()->set_value(0.61));
  rclcpp::executors::SingleThreadedExecutor executor;
  executor.add_node(node);
  const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(3);
  while (!received && std::chrono::steady_clock::now() < deadline)
  {
    ASSERT_EQ(system.write(now, period), hardware_interface::return_type::OK);
    executor.spin_once(std::chrono::milliseconds(10));
  }
  ASSERT_TRUE(received);
  EXPECT_EQ(received->name, std::vector<std::string>{ "joint1" });
  EXPECT_EQ(received->position, std::vector<double>{ 0.61 });
  EXPECT_DOUBLE_EQ(system.get_state("joint1/position"), 0.42);
}

TEST(TestTopicBasedSystem, velocity_only_feedback_preserves_position)
{
  auto params = topic_params();
  hardware_interface::InterfaceInfo velocity{};
  velocity.name = "velocity";
  params.hardware_info.joints.front().state_interfaces.push_back(velocity);
  topic_based_ros2_control::TopicBasedSystem system;
  ASSERT_EQ(system.init(params), hardware_interface::CallbackReturn::SUCCESS);
  ASSERT_EQ(system.on_export_state_interfaces().size(), 2u);
  ASSERT_EQ(system.on_export_command_interfaces().size(), 1u);
  ASSERT_EQ(system.on_configure(rclcpp_lifecycle::State{}), hardware_interface::CallbackReturn::SUCCESS);
  auto node = std::make_shared<rclcpp::Node>("test_topic_feedback");
  auto publisher = node->create_publisher<sensor_msgs::msg::JointState>("/robot_joint_states", 1);
  sensor_msgs::msg::JointState feedback;
  feedback.name = { "joint1" };
  feedback.velocity = { 1.25 };
  const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(3);
  do
  {
    publisher->publish(feedback);
    rclcpp::sleep_for(std::chrono::milliseconds(10));
    ASSERT_EQ(system.read(rclcpp::Time(0), rclcpp::Duration::from_seconds(0.02)), hardware_interface::return_type::OK);
  } while (system.get_state("joint1/velocity") == 0.0 && std::chrono::steady_clock::now() < deadline);
  EXPECT_DOUBLE_EQ(system.get_state("joint1/velocity"), 1.25);
  EXPECT_DOUBLE_EQ(system.get_state("joint1/position"), 0.42);
}

int main(int argc, char** argv)
{
  testing::InitGoogleTest(&argc, argv);
  rclcpp::init(argc, argv);

  return RUN_ALL_TESTS();
}
