FROM ros:jazzy-ros-base
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-foxglove-bridge ros-jazzy-rosbridge-server \
    ros-jazzy-sensor-msgs ros-jazzy-trajectory-msgs \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /so100
COPY so100_sim.launch.xml demo_trajectory.json ./
CMD ["ros2", "launch", "/so100/so100_sim.launch.xml", "address:=0.0.0.0"]
