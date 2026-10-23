#!/bin/bash

DEMO_PATH="/home/ram/.local/share/Steam/steamapps/common/Counter-Strike Global Offensive/game/csgo/demos"
CREATOR_PATH="src/demo_collector/image_creator.py"


for file in "$DEMO_PATH"/*; do
    if [[ -d "$file" ]]; then
        continue
    fi
    if [[ -e "$file" ]]; then
        uv run python "$CREATOR_PATH" "${file##*/}"
    fi
done