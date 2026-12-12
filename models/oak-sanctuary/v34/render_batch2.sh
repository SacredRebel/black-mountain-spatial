set -e
# V34-ARCH batch 2 (sample counts as delivered; 2-core CPU budget): rebuild the revised model and render every delivered view with pt.c.
cd "$(dirname "$0")"; mkdir -p batch2; [ -x pt ] || gcc -O3 -march=native -ffast-math -fopenmp pt.c -o pt -lm
python3 build_oak_v34.py batch2/out --obj
r(){ ./pt batch2/out/scene.bin batch2/out/mats.txt views/$1.txt batch2/$1.raw $2 $4 2> batch2/$1.log; python3 post.py batch2/$1.raw batch2/$1.png $3; }
r 01_exterior_hero 64 1.15
r 02_great_room 40 1.6
r 07_kitchen_dining 28 1.4
r 08_primary_suite 28 1.5
r 09_primary_bath 28 1.4
r 10_poolside 32 1.15
r 05_aerial 24 1.1
r 06_cutaway 24 1.0
r 12_cutaway_upper 24 1.0
python3 plans.py batch2/docs
