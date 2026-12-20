#!/usr/bin/env bash
# Run from the Mac with the simulation environment activated.
set -euo pipefail
cd "$(dirname "$0")"
host=${1:?Usage: bash plan.sh user@host [1-4]}
scene=${2:-2}
[[ "$scene" =~ ^[1-4]$ && "$host" != -* ]] || exit 2
dir="../recordings/so100_scene_$scene"
remote="so100_scene_$scene"
python prepare.py --scene "$scene"
ssh "$host" "mkdir -p ~/$remote"
scp "$dir"/{kinematics.yaml,joint_limits.yaml,ompl_planning.yaml,plan.launch.py,request.py,run_pi.py,so100.urdf,so100.srdf,request.json,service.txt} "$host:$remote/"
ssh "$host" "bash -c 'source /opt/ros/lyrical/setup.bash && python3 ~/$remote/run_pi.py'"
scp "$host:$remote/plan.json" "$dir/plan.json"
python record.py --plan "$dir/plan.json"
