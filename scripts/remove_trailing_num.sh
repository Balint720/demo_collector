#!/bin/bash

if [[ "$#" -ge 1 ]]; then
    folder="$1"
else
    folder=`pwd`
fi

for file in "$folder"/*; do
    if [[ -f "$file" ]]; then
        newname=$(sed -E -e "s/(.*)_[0-9]+(\.\w+)$/\1\2/" <<< "$file")
        mv "$file" "$newname"
    fi
done