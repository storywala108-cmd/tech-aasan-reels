#!/usr/bin/env bash
# shared runner setup (ubuntu-latest): current static ffmpeg (same major as the laptop), fonts, python deps, hyperframes
set -eo pipefail
sudo apt-get update -qq
sudo apt-get install -y -qq fonts-noto-core fonts-noto-color-emoji xz-utils >/dev/null
curl -sL -o /tmp/ff.tar.xz https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz
mkdir -p /tmp/ff && tar -xf /tmp/ff.tar.xz -C /tmp/ff --strip-components=1
sudo cp /tmp/ff/bin/ffmpeg /tmp/ff/bin/ffprobe /usr/local/bin/
ffmpeg -version | head -1
pip install -q -r requirements.txt
npm i -g hyperframes@0.10.17 >/dev/null 2>&1
echo "CHROME_PATH=$(which google-chrome || which chromium)" >> "$GITHUB_ENV"
# music and effects are licensed for use in videos, not for re-sharing, so the repo holds them encrypted
if [ -n "$ASSETS_KEY" ]; then openssl enc -d -aes-256-cbc -pbkdf2 -pass env:ASSETS_KEY -in assets/audio.enc | tar -xzf -; fi
