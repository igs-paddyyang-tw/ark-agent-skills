#!/bin/sh
# ark-game-art 範例：三條路徑各跑一次（在 skill 根目錄執行：sh examples/demo.sh [輸出目錄]）
set -e
S=scripts; M=examples/material; OUT=${1:-examples/output}
python examples/make_sample.py $M

# ① 一張立繪 → 5 個狀態 ＋ 一套冰色變體（只換橘色系，藍圍巾不動）
python $S/art_run.py $M/kitsu-still-green.png --run $OUT/still --name kitsu --size 128 --variant ice:hue=170:only=10-50

# ② 連續圖 → 照素材切格
python $S/art_run.py $M/kitsu-walk-magenta.png --run $OUT/walk --name kitsu --states walk:4

# ③ AI 狀態列：先準備提詞與導引圖（產圖交給你手上的影像模型，存到 $OUT/ai/raw/<state>.png 後再 --from-raw）
python $S/art_prompt.py $M/kitsu-still-green.png --run $OUT/ai --name kitsu --states walk:6,attack:5 --style "flat cartoon, bold dark outline"
echo "→ 開 $OUT/still/atlas/preview.html 看結果；AI 路徑產完圖後：python $S/art_run.py --from-raw $OUT/ai"
