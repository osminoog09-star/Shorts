#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"
test "$(id -u)" != 0
command -v ffmpeg >/dev/null
command -v ffprobe >/dev/null
python3 -c 'import sys; assert sys.version_info >= (3,11)'
python3 -m venv .venv
.venv/bin/pip install --no-cache-dir requests==2.32.5 beautifulsoup4==4.14.3 playwright==1.64.1
.venv/bin/python -m playwright install chromium
.venv/bin/python -B -m unittest -v test_worker
if [ "$#" = 1 ] && [ "$1" = "--speech" ]; then
  .venv/bin/pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.9.1 torchaudio==2.9.1
  .venv/bin/pip install --no-cache-dir qwen-tts==0.1.1 transformers==4.57.3 accelerate==1.12.0 soundfile==0.14.0 huggingface-hub==0.36.2
fi
echo 'Tested. No account login, service registration or releases were performed.'
