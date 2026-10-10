#!/bin/bash

readonly folder_from="$1"
readonly folder_to="$2"

if [[ ! -d "$folder_from"  ||  ! -d "$folder_to" ]]; then
    echo "Arguments given are not folders"
    echo "Arg1: $folder_from"
    echo "Arg2: $folder_to"
    exit 1
fi

recursive_file_move() {
    local current_dir="$1"

    for file in "$current_dir"/*; do
        [[ -e "$file" ]] || continue

        if [[ -d "$file" ]]; then
            recursive_file_move "$file"
            rm -d "${file%/*}"
        elif [[ -f "$file" ]]; then
            mv "$file" "$folder_to"
        fi
    done
}

recursive_file_move "$folder_from"