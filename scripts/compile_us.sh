#!/bin/bash
set -e

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
docker run --rm -v "$repo_root:/work" -w /work ubuntu:24.04 bash -ec '
    apt-get update -qq
    apt-get install -y -qq clang llvm libbpf-dev libelf-dev zlib1g-dev linux-tools-common linux-tools-generic gcc make > /dev/null
    bpftool=$(find /usr/lib -path "/usr/lib/linux-tools*" -type f -name bpftool | sort | tail -n 1)
    test -x "$bpftool"
    make build-monitor BPFTOOL="$bpftool"
'
