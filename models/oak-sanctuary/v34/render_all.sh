set -e
# Review stills from the existing CPU path tracer (pt.c, unchanged since V34). Not Cycles finals.
cd "$(dirname "$0")"; mkdir -p final; [ -x pt ] || gcc -O3 -march=native -ffast-math -fopenmp pt.c -o pt -lm; [ -f out/scene.bin ] || python3 build_oak_v34.py out --obj
r(){ ./pt out/scene.bin out/mats.txt views/$1.txt final/$1.raw $2 $4 2> final/$1.log; python3 post.py final/$1.raw final/$1.png $3; rm -f final/$1.raw; }
r 01_exterior_hero 32 1.15
r 02_great_room 24 1.6
r 03_clay_and_wire 12 1.0 clay
r 05_aerial 20 1.1
r 06_cutaway 20 1.0
r 07_kitchen_dining 24 1.7
r 08_primary_bedroom 24 2.8
r 09_primary_bath 24 2.3
r 10_gallery_junction 24 1.9
r 11_wellness_plunge 24 3.0
r 12_outdoor_living 24 1.15
r 13_roof_junction 24 1.15
r 14_entry_stair 24 2.0
python3 plans.py docs
echo ALLDONE > final/done.txt
