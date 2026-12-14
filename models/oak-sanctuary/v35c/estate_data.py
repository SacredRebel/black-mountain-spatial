"""Oak Sanctuary V35-C reference data: physical material specifications, opening assemblies,
room schedule metadata and the native planting register.

Values are typical published reference properties for concept-stage modelling (thermal mass,
envelope estimates, load take-off). They are NOT product data, test results or compliance
claims; each must be replaced with the selected manufacturer's data by the architect and
consultants. Units are SI: density kg/m3, thermal conductivity W/(m K), specific heat J/(kg K),
U-values W/(m2 K). 'solar_reflectance_est' is derived from the render albedo (luminance of
the base colour) and is an estimate only.
"""

REFERENCE_NOTE = ("Typical reference values for concept modelling; replace with manufacturer data. "
                  "Site is synthetic: hazard zone, structural, energy (Title 24) and accessibility checks are not performed.")

# category, density, conductivity, specific heat, emissivity, notes
MATERIAL_SPECS = {
    "Coursed warm limestone masonry": dict(category="masonry / natural stone", density=2300, conductivity=1.30, specific_heat=910, emissivity=.93,
        assembly="450-500 mm coursed limestone, lime mortar, insulated cavity behind (assumed)", notes="sawn-bed coursing; frost not critical at site latitude"),
    "Natural lime plaster": dict(category="interior finish", density=1600, conductivity=.70, specific_heat=1000, emissivity=.91,
        assembly="3-coat hydraulic lime plaster, hand-trowelled, 20 mm", notes="vapour-open"),
    "Exterior lime render | warm white": dict(category="exterior finish", density=1700, conductivity=.80, specific_heat=1000, emissivity=.91,
        assembly="NHL 3.5 lime render, 25 mm, mineral limewash", notes="also used for roof fascias"),
    "Wide-plank white oak floor": dict(category="timber flooring", species="Quercus alba", density=750, conductivity=.17, specific_heat=1600, emissivity=.90,
        assembly="20 mm engineered white oak, 300 mm boards, hardwax oil, on hydronic screed", notes="FSC certified"),
    "Cedar soffit slats": dict(category="timber cladding", species="Thuja plicata", density=370, conductivity=.11, specific_heat=1400, emissivity=.90,
        assembly="25 x 50 mm slats at 70 mm, acoustic fleece, on battens", notes="WUI check: if the site is in a fire hazard severity zone, CBC Chapter 7A requires ignition-resistant soffit materials"),
    "Smoked oak joinery": dict(category="joinery", species="Quercus robur, fumed", density=720, conductivity=.17, specific_heat=1600, emissivity=.90),
    "Natural oak joinery": dict(category="joinery / glulam", species="Quercus alba", density=720, conductivity=.17, specific_heat=1600, emissivity=.90,
        notes="glulam ribs: engineered timber, sizing by structural engineer"),
    "Honed travertine paving": dict(category="exterior paving", density=2450, conductivity=1.5, specific_heat=880, emissivity=.92,
        assembly="30 mm honed, filled travertine on pedestal or mortar bed", notes="specify wet DCOF >= 0.42 for pool surrounds"),
    "Honed travertine interior": dict(category="interior stone", density=2450, conductivity=1.5, specific_heat=880, emissivity=.92),
    "Dark bronze": dict(category="architectural metal", alloy="architectural bronze C38500", density=8470, conductivity=109, specific_heat=380, emissivity=.60,
        notes="patinated; thermally broken where used as window frame"),
    "Low-iron architectural glass": dict(category="glazing", density=2500, conductivity=1.0, specific_heat=840, emissivity=.84, ior=1.52,
        notes="see opening assemblies for IGU performance"),
    "Natural swimming pond water": dict(category="water", density=998, conductivity=.60, specific_heat=4182, emissivity=.96, ior=1.333,
        notes="biologically filtered, no chlorine; regeneration zone sized ~1:1 with swim zone"),
    "Pond bed | river stone and silt": dict(category="aggregate", density=1900, conductivity=1.8, specific_heat=840, emissivity=.94, assembly="washed river stone over EPDM liner and geotextile"),
    "Native meadow ground": dict(category="soil", density=1500, conductivity=.80, specific_heat=1300, emissivity=.95),
    "Living sedum roof": dict(category="green roof", density=1100, conductivity=.40, specific_heat=1200, emissivity=.95,
        assembly="extensive roof: 100-120 mm substrate, ~150 kg/m2 saturated, root barrier, drainage mat, waterproofing",
        notes="species mix should favour low-water natives (e.g. Dudleya, Sedum spathulifolium)"),
    "Granite boulder": dict(category="natural stone", density=2700, conductivity=2.9, specific_heat=790, emissivity=.94),
    "Decomposed granite path": dict(category="aggregate paving", density=1800, conductivity=.90, specific_heat=840, emissivity=.94, assembly="stabilised DG, 75 mm on compacted base"),
    "Chaparral hills": dict(category="synthetic terrain", notes="visual context only; not surveyed"),
    "Oat linen upholstery": dict(category="textile", composition="linen", notes="upholstery to CA TB 117-2013"),
    "Ivory boucle": dict(category="textile", composition="wool / alpaca boucle", notes="upholstery to CA TB 117-2013"),
    "Hand-loomed wool rug": dict(category="textile", composition="undyed wool", density=250),
    "Stacked limestone fireplace": dict(category="masonry", density=2300, conductivity=1.30, specific_heat=910, emissivity=.93,
        notes="firebox, flue and clearances to the appliance listing; chimney penetrates the roof assembly"),
    "Blackened steel firebox": dict(category="metal", density=7850, conductivity=50, specific_heat=490, emissivity=.80),
    "Fire glow": dict(category="render emitter", notes="visual emitter only; not a physical material"),
    "Warm pendant source": dict(category="render emitter", notes="represents 2700 K LED source"),
    "Handwoven rattan shade": dict(category="natural fibre", density=550),
    "Matte ceramic": dict(category="ceramic / vitreous china", density=2300, conductivity=1.5, specific_heat=850, emissivity=.92),
    "Coast live oak foliage": dict(category="vegetation", species="Quercus agrifolia"),
    "Olive foliage": dict(category="vegetation", notes="V34 material retained for index compatibility; no longer used in V35-C"),
    "Manzanita and sage shrubs": dict(category="vegetation", notes="V34 material retained for index compatibility; superseded by species materials"),
    "Deer grass blades": dict(category="vegetation", species="Muhlenbergia rigens"),
    "Oak bark": dict(category="vegetation", species="Quercus spp."),
    "Book spines": dict(category="contents", density=800),
    "Terracotta planter": dict(category="fired clay", density=1800, conductivity=.80, specific_heat=840, emissivity=.93),
    "Matte black metal": dict(category="metal", density=7850, conductivity=50, specific_heat=490, emissivity=.90, notes="powder-coated steel"),
    "Quartzite counters": dict(category="natural stone", density=2650, conductivity=5.0, specific_heat=800, emissivity=.92, assembly="30 mm leathered quartzite, mitred edge"),
    "Fluted white oak joinery": dict(category="joinery", species="Quercus alba", density=720, conductivity=.17, specific_heat=1600, emissivity=.90, assembly="18 mm fluted veneer on FSC birch ply carcasses"),
    "Honed limestone bath surfaces": dict(category="natural stone", density=2300, conductivity=1.30, specific_heat=910, emissivity=.93, notes="sealed; wet DCOF >= 0.42 for floors"),
    "Hand-glazed zellige tile | sage": dict(category="ceramic tile", density=1900, conductivity=.80, specific_heat=840, emissivity=.92),
    "Silvered mirror": dict(category="glazing", density=2500, conductivity=1.0, specific_heat=840, emissivity=.84, notes="6 mm copper-free silvered float glass"),
    "Artwork | pigment on linen": dict(category="contents", notes="placeholder works; no real artwork represented"),
    "Sculpture | honed basalt": dict(category="natural stone", density=2900, conductivity=2.0, specific_heat=840, emissivity=.94, notes="placeholder sculpture; abstract form"),
    "Weathered teak outdoor furniture": dict(category="timber", species="Tectona grandis (plantation, FSC)", density=650, conductivity=.16, specific_heat=1600, emissivity=.90),
    "Solution-dyed acrylic cushions | flax": dict(category="textile", composition="solution-dyed acrylic, quick-dry foam"),
    "Thermally modified ash decking": dict(category="timber decking", species="Fraxinus excelsior, thermally modified", density=600, conductivity=.12, specific_heat=1600, emissivity=.90,
        notes="WUI check: deck within 10 ft of structure may need ignition-resistant decking (CBC 709A)"),
    "Submerged dry-laid stone wall": dict(category="natural stone", density=2600, conductivity=2.5, specific_heat=800, emissivity=.94, assembly="dry-laid granite on liner protection fleece; top 0.35 m below water"),
    "Engelmann oak foliage | Quercus engelmannii": dict(category="vegetation", species="Quercus engelmannii"),
    "Toyon foliage and berries | Heteromeles arbutifolia": dict(category="vegetation", species="Heteromeles arbutifolia"),
    "California sagebrush | Artemisia californica": dict(category="vegetation", species="Artemisia californica"),
    "Black sage | Salvia mellifera": dict(category="vegetation", species="Salvia mellifera"),
    "Lemonade berry | Rhus integrifolia": dict(category="vegetation", species="Rhus integrifolia"),
    "Manzanita foliage | Arctostaphylos": dict(category="vegetation", species="Arctostaphylos glauca"),
    "California buckwheat | Eriogonum fasciculatum": dict(category="vegetation", species="Eriogonum fasciculatum"),
    "Western sycamore foliage | Platanus racemosa": dict(category="vegetation", species="Platanus racemosa"),
    "Western sycamore bark": dict(category="vegetation", species="Platanus racemosa"),
    "California bulrush | Schoenoplectus californicus": dict(category="vegetation", species="Schoenoplectus californicus"),
    "Yerba mansa | Anemopsis californica": dict(category="vegetation", species="Anemopsis californica"),
    "Santa Barbara sedge | Carex barbarae": dict(category="vegetation", species="Carex barbarae"),
}

OPENING_SPECS = {
    "GLZ-TRIPLE-LOWIRON": dict(description="Triple-glazed low-iron IGU, argon, warm-edge spacer, thermally broken bronze-clad frame",
        Ug=0.6, Uw_est=0.9, SHGC=0.30, VLT=0.62, safety="tempered or laminated in hazardous locations (CBC 2406)"),
    "GLZ-BALUSTRADE-LAMINATED": dict(description="Structural glass guard, 2 x 10 mm heat-strengthened laminated, ionoplast interlayer, bronze base shoe, oak handrail",
        guard_height_m=1.10, notes="exceeds the 0.914 m residential guard minimum (CRC R312); loads by engineer"),
    "GLZ-SKYLIGHT-LAMINATED": dict(description="Fixed laminated low-e skylight lens on oak curb", Ug=1.1, SHGC=0.25, VLT=0.55),
    "DOOR-EXT-OAK-BRONZE": dict(description="Solid oak pivot entry pair in bronze frame with glazed transom", clear_height_m=3.0, U_est=1.2),
    "DOOR-INT-OAK": dict(description="Solid oak flush door on concealed pivot", clear_width_m=0.9, clear_height_m=2.4),
    "DOOR-INT-OAK-POCKET": dict(description="Oak pocket slider", clear_width_m=0.85, clear_height_m=2.4),
}

OPENING_CODES = {"curtain wall": "CW", "curved curtain wall": "CW", "slot window": "SW", "entry door": "ED",
                 "interior door, oak, concealed": "ID", "interior door, oak, pocket": "PD", "gallery balustrade": "BA", "oculus skylight": "SK"}

# room id -> (name, level, finishes, ceiling description)
ROOMS = {
    "G01": ("Great room (double height, vaulted)", 0, "travertine floor, lime plaster, cedar vault on glulam ribs", "vault spring +6.80 m, crown +8.80 m, oculus"),
    "G02": ("Entry hall and colonnade", 0, "travertine floor, limestone, lime plaster", "+3.20 m"),
    "G03": ("Library and creative studio", 0, "white oak floor, oak shelving, lime plaster", "+3.20 m"),
    "G04": ("Powder room", 0, "limestone, fluted oak, bronze", "+3.20 m"),
    "G05": ("Wellness sanctuary (plunge, steam, treatment)", 0, "honed limestone, travertine, lime plaster", "+3.20 m"),
    "G06": ("Wellness bathroom", 0, "honed limestone, zellige", "+3.20 m"),
    "G07": ("Dining room", 0, "white oak floor, lime plaster", "+3.20 m"),
    "G08": ("Kitchen", 0, "white oak floor, fluted oak joinery, quartzite, zellige", "+3.20 m"),
    "G09": ("Guest suite 1", 0, "white oak floor, lime plaster", "+3.20 m"),
    "G10": ("Guest suite 1 bathroom", 0, "honed limestone, zellige", "+3.20 m"),
    "U01": ("Primary bedroom", 1, "white oak floor, lime plaster, fluted oak", "+6.90 m (3.40 m clear)"),
    "U02": ("Primary bathroom and dressing", 1, "honed limestone, fluted oak wardrobes, zellige shower", "+6.90 m"),
    "U03": ("Media lounge", 1, "white oak floor, fluted oak screen wall", "+6.90 m"),
    "U04": ("Gallery and landing", 1, "white oak floor, lime plaster, glass balustrade to light well", "+6.90 m; cedar soffit rises to +7.24 m over the light well"),
    "U05": ("Guest suite 2", 1, "white oak floor, lime plaster", "+6.90 m"),
    "U06": ("Guest suite 2 bathroom", 1, "honed limestone, zellige", "+6.90 m"),
    "U07": ("Guest suite 3", 1, "white oak floor, lime plaster", "+6.90 m"),
    "U08": ("Guest suite 3 bathroom", 1, "honed limestone, zellige", "+6.90 m"),
}

# WUCOLS IV water use, Region 3 (South Coastal), indicative: VL very low, L low, M moderate, H high
SPECIES = {
    "Quercus agrifolia": dict(common="coast live oak", habit="evergreen tree", mature_m="9-25 h", water="VL", native=True),
    "Quercus engelmannii": dict(common="Engelmann oak", habit="semi-deciduous tree", mature_m="6-15 h", water="VL", native=True,
                                notes="endemic to the Peninsular Ranges incl. inland San Diego County; replaces V34 olives"),
    "Platanus racemosa": dict(common="western sycamore", habit="deciduous riparian tree", mature_m="12-25 h", water="M", native=True),
    "Heteromeles arbutifolia": dict(common="toyon", habit="evergreen shrub", mature_m="2-5 h", water="L", native=True),
    "Heteromeles arbutifolia (container)": dict(common="toyon (interior container)", habit="evergreen shrub", mature_m="2-3 h", water="L", native=True),
    "Rhus integrifolia": dict(common="lemonade berry", habit="evergreen shrub", mature_m="1.5-3 h", water="L", native=True),
    "Arctostaphylos glauca": dict(common="bigberry manzanita", habit="evergreen shrub", mature_m="1.5-4 h", water="VL", native=True),
    "Artemisia californica": dict(common="California sagebrush", habit="aromatic shrub", mature_m="0.8-1.5 h", water="VL", native=True),
    "Salvia mellifera": dict(common="black sage", habit="aromatic shrub", mature_m="0.8-1.5 h", water="VL", native=True),
    "Salvia mellifera (planter)": dict(common="black sage (planter)", habit="aromatic shrub", mature_m="0.6-1.0 h", water="L", native=True),
    "Eriogonum fasciculatum": dict(common="California buckwheat", habit="low shrub", mature_m="0.5-1 h", water="VL", native=True),
    "Muhlenbergia rigens": dict(common="deergrass", habit="bunchgrass", mature_m="0.6-1.2 h", water="L", native=True),
    "Schoenoplectus californicus": dict(common="California bulrush", habit="emergent aquatic", mature_m="1.5-3 h", water="aquatic", native=True),
    "Carex barbarae": dict(common="Santa Barbara sedge", habit="sedge, wet margins", mature_m="0.4-0.8 h", water="M/aquatic margin", native=True),
    "Anemopsis californica": dict(common="yerba mansa", habit="perennial, shallow water / wet soil", mature_m="0.2-0.4 h", water="aquatic margin", native=True),
}
FIRE_NOTE = ("Fire-wise planting is a site-specific check: if the parcel lies in a fire hazard severity zone, keep "
             "Zone 0 (0-1.5 m from the building) non-combustible and space shrubs per the local fire authority. "
             "The terrace planters and the oaks near the terraces must be reviewed against that rule.")
