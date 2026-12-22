# L61 design language

One set of rules shared by the houses, the gardens and the World Builder components. Geometry here is a way of setting out: it gives proportion, rhythm and a plan that can be built with a peg and a cord. No healing, energetic or medical effect is claimed, and no Indigenous motif is used.

## Human scale first

| Rule | Value | Where it is checked |
|---|---|---|
| Clear body width on every route | 0.915 m | `landscape_l61.py`, `interaction_l61.py` |
| Level landing outside a ground-floor door | 1.5 m wide, 1.6 m deep | `landscape_l61.py` |
| Main garden walk / side path | 1.8 to 3.0 m / 1.2 to 1.8 m | garden modules |
| Riser and going | up to 0.178 m; 2R + G = 0.60 to 0.65 m | L60 tests, component tests |
| Ramp | 1:20 preferred, 1:12 limit, landing each 0.76 m of rise | component tests |
| Seat, raised bed | 0.45 m, 0.60 m high | garden modules |

If a figure and a person disagree, the person wins: the figure moves.

## Setting-out geometry

| Figure | Used for | Rule |
|---|---|---|
| Fibonacci module | courts, bays, terraces | 0.6, 1.2, 1.8, 3.0, 4.8, 7.8, 12.6, 20.4 m |
| Golden ratio 1.618 | rooms, crop blocks, courts | long side = short side x 1.618, within 1 % on the module |
| Golden spiral | herb walks | radius grows by 1.618 each quarter turn |
| Vesica piscis | beds, terraces, pools | two equal circles through each other's centres; length = 1.732 x width |
| Seed and flower of life | courts, clusters | equal circles on a hexagonal grid |
| Hexagon, octagon | pavilion, council house, garden rooms | equal sides, so one bay repeats |

Working places keep a plain working grid and say so: stable, arena and research plots are not dressed up as sacred geometry.

## Climate and land

- Eaves are sized from the summer sun at 34.45 N (L60 rule, `apply_solar_overhang`); deciduous vines shade pergolas in summer and let winter sun in.
- 1.5 m around every building stays unplanted and non-combustible. Crowns stay 3 m from buildings; court trees are listed for fire review.
- Planting is native, Mediterranean or food-bearing. Water use is indicative and needs a WUCOLS check for the site.
- Compost, rain gardens and swales are drawn where work happens, not as decoration.

## Materials

Rammed earth, limestone, timber and lime plaster lead; steel only where it carries, protects or edges. Each garden's material schedule names the specification of every surface.
