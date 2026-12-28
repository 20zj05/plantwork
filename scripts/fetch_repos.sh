#!/usr/bin/env bash
# 服务器端拉取仓库（无卡模式）。国内直连 github 常超时 → 自动逐个试镜像。
# 用法：bash scripts/fetch_repos.sh
[ -f /etc/network_turbo ] && source /etc/network_turbo || true   # autodl 学术加速（若有）

# 快速失败：连不上 25s 就换下一个镜像，避免每个等 130s
git config --global http.lowSpeedLimit 1000
git config --global http.lowSpeedTime 25

clone() {  # clone <user/repo> <dir>
  local repo="$1" dir="$2"
  if [ -d "$dir" ]; then echo "[skip] $dir 已存在"; return 0; fi
  local urls=(
    "https://github.com/${repo}"
    "https://ghfast.top/https://github.com/${repo}"
    "https://gh-proxy.com/https://github.com/${repo}"
    "https://mirror.ghproxy.com/https://github.com/${repo}"
    "https://kkgithub.com/${repo}"
    "https://gitclone.com/github.com/${repo}"
  )
  for u in "${urls[@]}"; do
    echo "[try] $u"
    if git clone --depth 1 "$u" "$dir"; then
      echo "[ok] $dir <= $u"; return 0
    fi
    rm -rf "$dir"
  done
  echo "[fail] $repo 所有镜像均失败（可手动换镜像或本地上传）"; return 0
}

clone tqwei05/PlantSeg PlantSeg-main
clone pratikkayal/PlantDoc-Dataset PlantDoc-Dataset-master
clone facebookresearch/sam2 sam2-main
# 可选 SAM1：clone facebookresearch/segment-anything segment-anything-main

echo "==== 完成 ===="
echo "PlantSeg 图像仍需 Zenodo 下到 PlantSeg-main/data/：https://doi.org/10.5281/zenodo.17719108"
echo "若全部镜像失败：本地已下好的仓库可改用 scp/autodl网盘 上传，或换镜像重试。"