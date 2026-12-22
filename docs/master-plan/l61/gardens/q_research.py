"""Research shed: paired comparison plots on a clear grid, weather station, compost trials and a rain-garden demonstration."""
import landscape_l61 as L
from landscape_l61 import rect, disc

AUTH = "independently authorised concept in concept-register-l58; unplaced"


def garden():
    bs = L.package("q-research")
    g = L.Garden("bm-l61/landscape/q-research", "Research shed: trial grounds", bs, (-40, -27, 52, 27), (0, -22),
                 "A clear 4.8 m grid of twelve paired comparison plots (control beside treatment, one factor changed), a weather station, four compost-recipe bays and a bare-versus-planted rain-garden comparison, all reached from one forecourt.", AUTH)
    PV, DG = "permeable-paver", "stabilised-dg"
    g.meadow("M-EDGE", rect(-40, -27, 52, 27), "native-meadow", "Native meadow")
    g.paving("Y-N", rect(-14, -27, 14, -6.5), PV, "Forecourt")
    g.inlay("I-TURN", [((0, -17), 6.0)], "bronze joint 10 mm", "12 m turning circle")
    g.paving("R-E", rect(10, -3.8, 18, -0.2), DG, "Equipment lane 3.6 m")
    # trial field: plots 4.8 x 4.8 m (8 modules of 0.6 m); a pair is control | treatment; aisles 1.8 m, tractor aisle 3.6 m
    X = [18.0, 29.4, 40.8]; Yr = [-15.2, -8.6, -0.2, 6.4]
    g.paving("F-AISLES", rect(16.5, -15.8, 50.4, 11.8), DG, "Trial field aisles")
    g.paving("F-TRACTOR", rect(16.5, -3.8, 50.4, -0.2), DG, "Tractor aisle 3.6 m")
    treat = ["cover crop between rows", "compost 5 cm", "straw mulch", "drip irrigation", "native hedgerow strip", "no-till", "companion flowers", "compost tea-free control swap", "wood-chip mulch", "reduced irrigation", "legume cover", "crop rotation"]
    k = 0
    for j, y in enumerate(Yr):
        for i, x in enumerate(X):
            g.crop(f"PL-{j + 1}{i + 1}C", rect(x, y, x + 4.8, y + 4.8), "annual-vegetables", .6, 0, f"Plot {j + 1}{i + 1} control", pair=f"{j + 1}{i + 1}")
            g.crop(f"PL-{j + 1}{i + 1}T", rect(x + 4.8, y, x + 9.6, y + 4.8), "annual-vegetables", .6, 0, f"Plot {j + 1}{i + 1} treatment: {treat[k]}", pair=f"{j + 1}{i + 1}"); k += 1
    g.bed("B-POLL", rect(18, -20.5, 50, -18.5), {"yarrow": .3, "buckwheat": .3, "california-fuchsia": .4}, "Pollinator survey strip")
    g.path("P-POLL", [(14, -22), (46, -22)], 1.8, DG, "Pollinator survey walk")
    g.path("P-POLL2", [(46, -22), (46, -16.5)], 1.8, DG, "Walk to the field")
    g.paving("P-POLL3", rect(44.5, -17, 47.5, -15.2), DG, "Field entry")
    # weather station (mast at the centre of a 6 m pad; clear of trees)
    g.path("P-W", [(-13, -8), (-13, 20)], 1.8, DG, "West walk")
    g.path("P-WX", [(-13, -2), (-29, -2)], 1.8, DG, "Walk to the weather station")
    g.paving("W-PAD", disc((-30, -2), 3.2, 36), DG, "Weather station pad")
    g.structure("W-MAST", rect(-30.2, -2.2, -29.8, -1.8), 10.0, "steel-frame", "10 m wind mast"); g.structure("W-SHELTER", rect(-32.2, -2.5, -31.4, -1.7), 1.5, "steel-frame", "Instrument shelter")
    # compost recipe trials, south of the shed
    g.paving("C-APRON", rect(-14, 8, 10, 15), PV, "Compost trial apron")
    for i in range(4): g.compost(f"K-{i + 1}", rect(-12.6 + i * 5.4, 15, -9.0 + i * 5.4, 18.6), 1.2, f"Compost recipe bay {'ABCD'[i]}")
    g.path("P-C", [(-13, 11), (-14, 11)], 1.8, DG, "Link")
    # rain garden comparison: gravel (control) beside planted basin (treatment)
    g.path("P-RG", [(-13, 12), (-32, 12)], 1.8, DG, "Walk to the rain-garden comparison")
    g.paving("RG-CTRL", rect(-30, 13.2, -24.6, 19), "gravel", "Control: gravel surface (runoff)")
    g.bed("RG-TREAT", rect(-23.4, 13.2, -18, 19), {"juncus": .3, "deergrass": .4, "yerba-mansa": .3}, "Treatment: planted rain-garden basin")
    g.tree("T-O1", (-33, -18), "coast-live-oak"); g.tree("T-R1", (-34, 20), "toyon"); g.tree("T-R2", (44, 20), "western-redbud"); g.tree("T-O2", (25, 21), "olive")
    g.geo("Working grid", "PL-11C..PL-43T", "plain 0.6 m module working grid: plots 4.8 x 4.8 m (8 modules), 1.8 m aisles, one 3.6 m tractor aisle; control sits beside treatment so soil and slope match; not a sacred-geometry plan")
    d = g.destination
    d("D-FORE", "Research forecourt", (0, -13), "community-stewardship", "gather", "Visitors meet the researchers here before walking the trial grounds.")
    d("D-PAIR", "Paired comparison plots", (34.2, -9.5), "regenerative-farming", "follow", "Change one thing between two matching plots to see what it does.")
    d("D-POLL", "Pollinator survey strip", (30, -22), "native-ecology", "observe", "Counting insects on set dates shows how flowering strips are used.")
    d("D-WX", "Weather station", (-30, 0.2), "renewable-energy", "observe", "A weather station records sunshine, wind and rain so trial results can be compared between seasons.")
    d("D-COMP", "Compost recipe bays", (-3, 12), "regenerative-farming", "tend", "Four bays test different mixes and turning schedules side by side.")
    d("D-RAIN", "Rain-garden comparison", (-24, 12), "water-conservation", "observe", "A gravel surface and a planted basin receive the same roof water so runoff and infiltration can be compared.")
    return g, (1, 0.0)
