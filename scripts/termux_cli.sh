#!/usr/bin/env bash
# Unified Termux helper for MotionStudio-Unified
# Usage:
#   ./scripts/termux_cli.sh ai "عنوان موضوعك"
#   ./scripts/termux_cli.sh gold "3 Ways to Spot Fake Gold"
#   ./scripts/termux_cli.sh html episodes/ep04.html simlogic_en default
#   ./scripts/termux_cli.sh cut /storage/emulated/0/Download/raw.mp4 1.12
set -euo pipefail
REPO="dfgfrggerrttt-maker/MotionStudio-Unified"
DL="/storage/emulated/0/Download"
CMD="${1:-help}"

case "$CMD" in
  ai)
    TOPIC="${2:-}"
    THEME="${3:-auto}"
    gh workflow run ai_channel_pipeline.yml -R "$REPO" -f channel=yt_ai_ar -f topic="$TOPIC" -f theme="$THEME"
    echo "✅ Dispatched yt_ai_ar (will arrive on Telegram with thumbnail.jpg)."
    ;;
  gold)
    TOPIC="${2:?Provide Gold topic title}"
    THEME="${3:-auto}"
    gh workflow run ai_channel_pipeline.yml -R "$REPO" -f channel=fb_gold_en -f topic="$TOPIC" -f theme="$THEME"
    sleep 4
    RUN_ID=$(gh run list -R "$REPO" --workflow=ai_channel_pipeline.yml --limit 1 --json databaseId --jq '.[0].databaseId')
    gh run watch "$RUN_ID" -R "$REPO" --exit-status
    mkdir -p "$DL/MotionStudio_Gold_$RUN_ID"
    gh run download "$RUN_ID" -R "$REPO" -D "$DL/MotionStudio_Gold_$RUN_ID"
    # EP101_MOVIES_ROUTED: move videos into /storage/emulated/0/Movies/<Platform>/
    python3 "$(dirname "$0")/route_video.py" "${CHANNEL:-${2:-youtube}}" "$DL/MotionStudio_Gold_$RUN_ID" || true
    echo "✅ Downloaded MP4 + thumbnail.jpg to $DL/MotionStudio_Gold_$RUN_ID"
    ;;
  html)
    FILE="${2:?Provide HTML path inside repo}"
    CH="${3:-simlogic_en}"
    MODE="${4:-default}"
    gh workflow run render_html.yml -R "$REPO" -f channel="$CH" -f episode="$FILE" -f size_mode="$MODE"
    sleep 4
    RUN_ID=$(gh run list -R "$REPO" --workflow=render_html.yml --limit 1 --json databaseId --jq '.[0].databaseId')
    gh run watch "$RUN_ID" -R "$REPO" --exit-status
    mkdir -p "$DL/MotionStudio_${CH}_$RUN_ID"
    gh run download "$RUN_ID" -R "$REPO" -D "$DL/MotionStudio_${CH}_$RUN_ID"
    # EP101_MOVIES_ROUTED: move videos into /storage/emulated/0/Movies/<Platform>/
    python3 "$(dirname "$0")/route_video.py" "${CHANNEL:-${2:-youtube}}" "$DL/MotionStudio_${CH}_$RUN_ID" || true
    echo "✅ Downloaded MP4 + thumbnail.jpg to $DL/MotionStudio_${CH}_$RUN_ID"
    ;;
  *)
    echo "Usage:"
    echo "  $0 ai   \"موضوع عربي\" [theme]"
    echo "  $0 gold \"Gold English Topic\" [theme]"
    echo "  $0 html episodes/ep04.html simlogic_en [default|shorts_9x16]"
    ;;
esac

# EP100 Storage Router helper
route_to_movies() {
  python3 "$(dirname "$0")/route_video.py" "$1" "$2"
}
