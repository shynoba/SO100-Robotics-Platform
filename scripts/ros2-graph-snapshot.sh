#!/usr/bin/env bash
# Read-only snapshot of discovered ROS 2 entities. Run inside the ROS environment.
set -u
if ! command -v ros2 >/dev/null 2>&1; then
  echo 'ROS 2 CLI unavailable. Source the ROS 2 environment first.' >&2
  exit 1
fi
printf '# ROS 2 graph snapshot (UTC)\n'; date -u '+%Y-%m-%dT%H:%M:%SZ'
printf 'ROS_DISTRO=%s\nROS_DOMAIN_ID=%s\n' "${ROS_DISTRO:-unset}" "${ROS_DOMAIN_ID:-0 (default)}"
printf '\n## Nodes\n'; ros2 node list
printf '\n## Topics and types\n'; ros2 topic list -t
printf '\n## Services and types\n'; ros2 service list -t
printf '\n## Actions and types\n'; ros2 action list -t
printf '\n## SO-100 simulation topic endpoints\n'
for topic in /so100/sim/trajectory /so100/sim/joint_states /so100/sim/trajectory_status; do
  printf '\n### %s\n' "$topic"; ros2 topic info "$topic" --verbose || true
done
