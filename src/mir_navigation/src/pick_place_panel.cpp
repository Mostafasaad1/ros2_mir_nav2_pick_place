#include "pick_place_panel.hpp"
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QGridLayout>
#include <QDoubleSpinBox>
#include <QLineEdit>
#include <QPushButton>
#include <QLabel>
#include <rviz_common/display_context.hpp>

namespace mir_navigation
{

PickPlacePanel::PickPlacePanel(QWidget * parent)
: rviz_common::Panel(parent)
{
  // Layout
  auto * layout = new QVBoxLayout(this);
  auto * grid = new QGridLayout();

  // Pick Pose Inputs
  grid->addWidget(new QLabel("Pick X:"), 0, 0);
  pick_x_spin_ = new QDoubleSpinBox(this);
  pick_x_spin_->setRange(-20.0, 20.0);
  pick_x_spin_->setSingleStep(0.1);
  pick_x_spin_->setValue(-0.20);
  grid->addWidget(pick_x_spin_, 0, 1);

  grid->addWidget(new QLabel("Pick Y:"), 0, 2);
  pick_y_spin_ = new QDoubleSpinBox(this);
  pick_y_spin_->setRange(-20.0, 20.0);
  pick_y_spin_->setSingleStep(0.1);
  pick_y_spin_->setValue(1.00);
  grid->addWidget(pick_y_spin_, 0, 3);

  // Place Pose Inputs
  grid->addWidget(new QLabel("Place X:"), 1, 0);
  place_x_spin_ = new QDoubleSpinBox(this);
  place_x_spin_->setRange(-20.0, 20.0);
  place_x_spin_->setSingleStep(0.1);
  place_x_spin_->setValue(6.00);
  grid->addWidget(place_x_spin_, 1, 1);

  grid->addWidget(new QLabel("Place Y:"), 1, 2);
  place_y_spin_ = new QDoubleSpinBox(this);
  place_y_spin_->setRange(-20.0, 20.0);
  place_y_spin_->setSingleStep(0.1);
  place_y_spin_->setValue(0.00);
  grid->addWidget(place_y_spin_, 1, 3);

  // Payload Name Input
  grid->addWidget(new QLabel("Payload Name:"), 2, 0);
  payload_input_ = new QLineEdit("quickstart_box", this);
  grid->addWidget(payload_input_, 2, 1, 1, 3);

  layout->addLayout(grid);

  // Start Button
  start_button_ = new QPushButton("Start Mission", this);
  layout->addWidget(start_button_);

  // Status Label
  status_label_ = new QLabel("Status: Idle", this);
  status_label_->setWordWrap(true);
  layout->addWidget(status_label_);

  connect(start_button_, &QPushButton::clicked, this, &PickPlacePanel::sendMission);
}

PickPlacePanel::~PickPlacePanel()
{
}

void PickPlacePanel::onInitialize()
{
  // Get raw ROS node from RViz context to initialize clients/subscribers
  auto rviz_node = getDisplayContext()->getRosNodeAbstraction().lock()->get_raw_node();
  node_ = rviz_node;
  
  // Create Service Client
  client_ = node_->create_client<pick_place_interfaces::srv::ExecuteMission>("pick_place_mission");
}

void PickPlacePanel::sendMission()
{
  if (!client_) {
    status_label_->setText("Error: ROS Client not initialized.");
    return;
  }

  if (!client_->service_is_ready()) {
    status_label_->setText("Status: Service /pick_place_mission not available.");
    return;
  }

  auto request = std::make_shared<pick_place_interfaces::srv::ExecuteMission::Request>();
  
  request->pick_pose.header.frame_id = "map";
  request->pick_pose.header.stamp = node_->now();
  request->pick_pose.pose.position.x = pick_x_spin_->value();
  request->pick_pose.pose.position.y = pick_y_spin_->value();
  request->pick_pose.pose.position.z = 0.0;
  request->pick_pose.pose.orientation.w = 1.0;

  request->place_pose.header.frame_id = "map";
  request->place_pose.header.stamp = node_->now();
  request->place_pose.pose.position.x = place_x_spin_->value();
  request->place_pose.pose.position.y = place_y_spin_->value();
  request->place_pose.pose.position.z = 0.0;
  request->place_pose.pose.orientation.w = 1.0;

  request->payload_name = payload_input_->text().toStdString();

  status_label_->setText("Status: Sending mission request...");
  start_button_->setEnabled(false);

  // Call service asynchronously
  using ServiceResponseFuture = rclcpp::Client<pick_place_interfaces::srv::ExecuteMission>::SharedFuture;
  auto response_received_callback = [this](ServiceResponseFuture future) {
    start_button_->setEnabled(true);
    try {
      auto result = future.get();
      if (result->success) {
        status_label_->setText(QString("Status: Success! ") + QString::fromStdString(result->message));
      } else {
        status_label_->setText(QString("Status: Failed! ") + QString::fromStdString(result->message));
      }
    } catch (const std::exception & e) {
      status_label_->setText(QString("Status: Exception! ") + QString::fromStdString(e.what()));
    }
  };

  client_->async_send_request(request, response_received_callback);
}

}  // namespace mir_navigation

#include <pluginlib/class_list_macros.hpp>
PLUGINLIB_EXPORT_CLASS(mir_navigation::PickPlacePanel, rviz_common::Panel)
