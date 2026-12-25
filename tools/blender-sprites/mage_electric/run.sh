#!/bin/bash
# scratch: splice section.py into my mage.py, render, build row.png. usage: ./run.sh [extra mage.py args]
cd "C:/Users/skyse/OneDrive/Documents/fantasy-arena-endless"
D=tools/blender-sprites/mage_electric
node $D/build_section.cjs || exit 1
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P $D/mage.py -- --element electric "$@" 2>&1 | grep -v "^$\|^Blender\|done (" 
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P $D/sheet.py -- row 2>&1 | grep -i "error\|Trace\|wrote"
