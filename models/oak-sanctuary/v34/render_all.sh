set -e
cd "$(dirname "$0")"; mkdir -p final; [ -x pt ] || gcc -O3 -march=native -ffast-math -fopenmp pt.c -o pt -lm; [ -f out/scene.bin ] || python3 build_oak_v34.py out
./pt out/scene.bin out/mats.txt views/01_exterior_hero.txt final/ext.raw 64 2> final/ext.log; python3 post.py final/ext.raw final/01_exterior_hero.png 1.15
./pt out/scene.bin out/mats.txt views/02_great_room.txt final/int.raw 48 2> final/int.log; python3 post.py final/int.raw final/02_great_room.png 1.6
./pt out/scene.bin out/mats.txt views/03_clay_and_wire.txt final/clay.raw 24 clay 2> final/clay.log; python3 post.py final/clay.raw final/03_clay_exterior.png 1.0
./pt out/scene.bin out/mats.txt views/03_clay_and_wire.txt final/wire.raw 8 wire 2> final/wire.log; python3 post.py final/wire.raw final/04_wireframe_exterior.png 1.0
./pt out/scene.bin out/mats.txt views/05_aerial.txt final/aer.raw 32 2> final/aer.log; python3 post.py final/aer.raw final/05_aerial_overview.png 1.1
./pt out/scene.bin out/mats.txt views/06_cutaway.txt final/cut.raw 32 2> final/cut.log; python3 post.py final/cut.raw final/06_cutaway_ground.png 1.0
echo ALLDONE > final/done.txt
