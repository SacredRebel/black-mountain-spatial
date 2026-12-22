#!/bin/sh
# Render L63 review images with the L06 CPU path tracer (render/pt.c, from the V34 Oak pilot). Not Blender/Cycles.
# usage: sh render_l63.sh [ASSET_ID ...]   (default: all in out/)
cd "$(dirname "$0")"; [ -x render/pt ] || gcc -O3 -march=native -ffast-math -fopenmp render/pt.c -o render/pt -lm
for d in ${@:-$(ls out)}; do
  o=out/$d; f=$(python3 -c "import sys,json;sys.path.insert(0,'.');import build_l63 as B;print([str(B.folder(c)) for c in B.CO.REG if c['aid']=='$d'][0])")
  [ -f "$f/render-hero.jpg" ] && [ -f "$f/render-interior.jpg" ] && [ -f "$f/elevation-south.jpg" ] && continue
  ./render/pt $o/scene.bin $o/mats.txt $o/hero.txt $o/hero.raw ${SPP_HERO:-10} 2>/dev/null && python3 render/post.py $o/hero.raw $o/hero.png 1.12 >/dev/null
  ./render/pt $o/scene.bin $o/mats.txt $o/interior.txt $o/int.raw ${SPP_INT:-12} 2>/dev/null && python3 render/post.py $o/int.raw $o/int.png 1.9 >/dev/null
  ./render/pt $o/scene_elev.bin $o/mats.txt $o/elev.txt $o/elev.raw ${SPP_ELEV:-6} 2>/dev/null && python3 render/post.py $o/elev.raw $o/elev.png 1.1 >/dev/null
  python3 -c "import cv2;[cv2.imwrite('$f/'+b, cv2.imread('$o/'+a), [cv2.IMWRITE_JPEG_QUALITY, 88]) for a,b in (('hero.png','render-hero.jpg'),('int.png','render-interior.jpg'),('elev.png','elevation-south.jpg'))]"
  rm -f $o/*.raw $o/*.raw.*; echo "$d done"
done
