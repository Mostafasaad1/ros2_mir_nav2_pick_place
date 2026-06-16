#ifndef PICK_PLACE_PANEL_HPP_
#define PICK_PLACE_PANEL_HPP_

#include <rviz_common/panel.hpp>
#include <rclcpp/rclcpp.hpp>
#include <pick_place_interfaces/srv/execute_mission.hpp>

class QDoubleSpinBox;
class QLineEdit;
class QPushButton;
class QLabel;

namespace mir_navigation
{

class PickPlacePanel : public rviz_common::Panel
{
  Q_OBJECT
public:
  explicit PickPlacePanel(QWidget * parent = nullptr);
  virtual ~PickPlacePanel();

  void onInitialize() override;

protected Q_SLOTS:
  void sendMission();

protected:
  // ROS Node & Service Client
  rclcpp::Node::SharedPtr node_;
  rclcpp::Client<pick_place_interfaces::srv::ExecuteMission>::SharedPtr client_;

  // UI Widgets
  QDoubleSpinBox * pick_x_spin_;
  QDoubleSpinBox * pick_y_spin_;
  QDoubleSpinBox * place_x_spin_;
  QDoubleSpinBox * place_y_spin_;
  QLineEdit * payload_input_;
  QPushButton * start_button_;
  QLabel * status_label_;
};

}  // namespace mir_navigation

#endif  // PICK_PLACE_PANEL_HPP_
