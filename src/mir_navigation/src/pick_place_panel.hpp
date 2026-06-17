#ifndef PICK_PLACE_PANEL_HPP_
#define PICK_PLACE_PANEL_HPP_

#include <rviz_common/panel.hpp>
#include <rclcpp/rclcpp.hpp>
#include <pick_place_interfaces/srv/execute_mission.hpp>
#include <geometry_msgs/msg/pose_stamped.hpp>

class QDoubleSpinBox;
class QLineEdit;
class QPushButton;
class QLabel;

namespace mir_navigation
{

enum class CaptureState {
  NONE,
  WAITING_PICK,
  WAITING_PLACE
};

class PickPlacePanel : public rviz_common::Panel
{
  Q_OBJECT
public:
  explicit PickPlacePanel(QWidget * parent = nullptr);
  virtual ~PickPlacePanel();

  void onInitialize() override;

Q_SIGNALS:
  void poseReceived(double x, double y);

protected Q_SLOTS:
  void sendMission();
  void startPickCapture();
  void startPlaceCapture();
  void onPoseReceived(double x, double y);

protected:
  // ROS Node & Service Client
  rclcpp::Node::SharedPtr node_;
  rclcpp::Client<pick_place_interfaces::srv::ExecuteMission>::SharedPtr client_;
  rclcpp::Subscription<geometry_msgs::msg::PoseStamped>::SharedPtr pose_sub_;

  // UI Widgets
  QDoubleSpinBox * pick_x_spin_;
  QDoubleSpinBox * pick_y_spin_;
  QDoubleSpinBox * place_x_spin_;
  QDoubleSpinBox * place_y_spin_;
  QLineEdit * payload_input_;
  QPushButton * start_button_;
  QPushButton * set_pick_btn_;
  QPushButton * set_place_btn_;
  QLabel * status_label_;

  // State
  CaptureState capture_state_ = CaptureState::NONE;

  // ROS Callback
  void goalPoseCallback(const geometry_msgs::msg::PoseStamped::SharedPtr msg);
};

}  // namespace mir_navigation

#endif  // PICK_PLACE_PANEL_HPP_
