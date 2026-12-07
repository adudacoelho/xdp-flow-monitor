#!/bin/bash
set -e

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
docker run --rm -v "$repo_root:/work" -w /work ubuntu:22.04 bash -ec '
    apt-get update -qq
    apt-get install -y -qq clang llvm libbpf-dev make gcc-multilib > /dev/null
    make build-bpf
'
