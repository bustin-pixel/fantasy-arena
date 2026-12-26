#!/bin/bash
# sizes.sh WxH : every arena at that size, then sheets of six -> out/_mock_size<n>.png
cd "$(dirname "$0")"; bash arena.sh depths bonefields wilds overgrowth sealed_vault deep_forge eclipse_spire fallen_cathedral shadow_pit greenfield colosseum glade sanctum emberdeep frostveil mire fey_court crystal_hollow @$1; node mock.cjs size $1
