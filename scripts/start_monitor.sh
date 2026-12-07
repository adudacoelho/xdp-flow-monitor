#!/bin/bash
repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
IFLINK=$(docker exec clab-xdp-ddos-atacante1 cat /sys/class/net/eth0/iflink)
IFACE=$(ip link show | grep "^${IFLINK}:" | awk -F': ' '{print $2}' | cut -d'@' -f1)
echo "Interface atacante1: $IFACE"
sudo "$repo_root/build/flow_monitor" "$IFACE"
