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

  // Set Pick from Map Button
  set_pick_btn_ = new QPushButton("Set Pick from Map", this);
  grid->addWidget(set_pick_btn_, 1, 0, 1, 4);

  // Place Pose Inputs
  grid->addWidget(new QLabel("Place X:"), 2, 0);
  place_x_spin_ = new QDoubleSpinBox(this);
  place_x_spin_->setRange(-20.0, 20.0);
  place_x_spin_->setSingleStep(0.1);
  place_x_spin_->setValue(6.00);
  grid->addWidget(place_x_spin_, 2, 1);

  grid->addWidget(new QLabel("Place Y:"), 2, 2);
  place_y_spin_ = new QDoubleSpinBox(this);
  place_y_spin_->setRange(-20.0, 20.0);
  place_y_spin_->setSingleStep(0.1);
  place_y_spin_->setValue(0.00);
  grid->addWidget(place_y_spin_, 2, 3);

  // Set Place from Map Button
  set_place_btn_ = new QPushButton("Set Place from Map", this);
  grid->addWidget(set_place_btn_, 3, 0, 1, 4);

  // Payload Name Input
  grid->addWidget(new QLabel("Payload Name:"), 4, 0);
  payload_input_ = new QLineEdit("quickstart_box", this);
  grid->addWidget(payload_input_, 4, 1, 1, 3);

  layout->addLayout(grid);

  // Start Button
  start_button_ = new QPushButton("Start Mission", this);
  layout->addWidget(start_button_);

  // Status Label
  status_label_ = new QLabel("Status: Idle", this);
  status_label_->setWordWrap(true);
  layout->addWidget(status_label_);

  connect(start_button_, &QPushButton::clicked, this, &PickPlacePanel::sendMission);
  connect(set_pick_btn_, &QPushButton::clicked, this, &PickPlacePanel::startPickCapture);
  connect(set_place_btn_, &QPushButton::clicked, this, &PickPlacePanel::startPlaceCapture);
  connect(this, &PickPlacePanel::poseReceived, this, &PickPlacePanel::onPoseReceived);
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

  // Create Subscriber to /goal_pose
  pose_sub_ = node_->create_subscription<geometry_msgs::msg::PoseStamped>(
    "goal_pose",
    10,
    std::bind(&PickPlacePanel::goalPoseCallback, this, std::placeholders::_1)
  );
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

void PickPlacePanel::startPickCapture()
{
  if (capture_state_ != CaptureState::NONE) {
    // Reset if clicked again
    capture_state_ = CaptureState::NONE;
    set_pick_btn_->setText("Set Pick from Map");
    set_place_btn_->setText("Set Place from Map");
    set_pick_btn_->setEnabled(true);
    set_place_btn_->setEnabled(true);
    start_button_->setEnabled(true);
    status_label_->setText("Status: Capture cancelled.");
    return;
  }

  capture_state_ = CaptureState::WAITING_PICK;
  set_pick_btn_->setText("Waiting for 2D Goal click...");
  set_place_btn_->setEnabled(false);
  start_button_->setEnabled(false);
  status_label_->setText("Status: Select \"2D Goal Pose\" in RViz toolbar and click the pick point on the map.");
}

void PickPlacePanel::startPlaceCapture()
{
  if (capture_state_ != CaptureState::NONE) {
    // Reset if clicked again
    capture_state_ = CaptureState::NONE;
    set_pick_btn_->setText("Set Pick from Map");
    set_place_btn_->setText("Set Place from Map");
    set_pick_btn_->setEnabled(true);
    set_place_btn_->setEnabled(true);
    start_button_->setEnabled(true);
    status_label_->setText("Status: Capture cancelled.");
    return;
  }

  capture_state_ = CaptureState::WAITING_PLACE;
  set_place_btn_->setText("Waiting for 2D Goal click...");
  set_pick_btn_->setEnabled(false);
  start_button_->setEnabled(false);
  status_label_->setText("Status: Select \"2D Goal Pose\" in RViz toolbar and click the place point on the map.");
}

void PickPlacePanel::goalPoseCallback(const geometry_msgs::msg::PoseStamped::SharedPtr msg)
{
  if (capture_state_ == CaptureState::NONE) {
    return;
  }

  // Extract coordinates
  double x = msg->pose.position.x;
  double y = msg->pose.position.y;

  // Emit Qt Signal (for thread-safe UI update)
  Q_EMIT poseReceived(x, y);
}

void PickPlacePanel::onPoseReceived(double x, double y)
{
  if (capture_state_ == CaptureState::WAITING_PICK) {
    pick_x_spin_->setValue(x);
    pick_y_spin_->setValue(y);
    status_label_->setText(QString("Status: Set Pick coordinates to (%1, %2)").arg(x).arg(y));
  } else if (capture_state_ == CaptureState::WAITING_PLACE) {
    place_x_spin_->setValue(x);
    place_y_spin_->setValue(y);
    status_label_->setText(QString("Status: Set Place coordinates to (%1, %2)").arg(x).arg(y));
  }

  // Restore UI state
  capture_state_ = CaptureState::NONE;
  set_pick_btn_->setText("Set Pick from Map");
  set_place_btn_->setText("Set Place from Map");
  set_pick_btn_->setEnabled(true);
  set_place_btn_->setEnabled(true);
  start_button_->setEnabled(true);
}

}  // namespace mir_navigation

#include <pluginlib/class_list_macros.hpp>
PLUGINLIB_EXPORT_CLASS(mir_navigation::PickPlacePanel, rviz_common::Panel)
