#!/bin/bash

only_text=false
folder_from=""

for arg in "$@"; do
    case "$arg" in
        --only-txt)
            only_text=true
            ;;
        --*)
            echo "Unknown option: $arg" >&2
            exit 1
            ;;
        *)
            if [[ -n "$folder_from" ]]; then
                echo "Too many folder arguments" >&2
                exit 1
            fi
            folder_from="$arg"
            ;;
    esac
done

readonly folder_to="/home/ram/Projects/counter_strike_cv/solution/collection/labeled_images"

if [[ ! -d "$folder_from" ]]; then
    echo "Argument given is not a folder"
    echo "Arg1: $folder_from"
    exit 1
fi

folder_images="${folder_to}/images"
folder_labels="${folder_to}/labels"

mkdir "$folder_images"
mkdir "$folder_labels"

recursive_file_move() {
    local current_dir="$1"

    for file in "$current_dir"/*; do
        [[ -e "$file" ]] || continue

        if [[ -d "$file" ]]; then
            recursive_file_move "$file"
        elif [[ -f "$file" ]]; then
            if [[ "$file" =~ \.txt ]]; then
                cp "$file" "$folder_labels"
            elif [[ "$only_text" == false ]] && [[ ! "$file" =~ _hitbox ]]; then
                cp "$file" "$folder_images"
            fi
        fi
    done
}

recursive_file_move "$folder_from"