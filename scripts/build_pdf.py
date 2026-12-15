
import json, re, datetime, os
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, KeepTogether, NextPageTemplate)
from PIL import Image as PILImage

B = '/tmp/bmr/'
rows = json.load(open(B+'rows.json')); ROWS = {r['APN10']: r for r in rows}
program = json.load(open(B+'program.json')); stats = json.load(open(B+'stats.json'))
ROLE_OF = {p: g for g in program for p in g['parcels']}
TODAY = 'September 27, 2026'
DOCTITLE = 'Black Mountain Ranch — Land, Constraints & Program Framework'

GREEN = colors.HexColor('#1f3d2b'); GOLD = colors.HexColor('#b8860b'); GREY = colors.HexColor('#555555'); LIGHT = colors.HexColor('#eef3ee'); RULE = colors.HexColor('#c9d3c9')
base = ParagraphStyle('base', fontName='Helvetica', fontSize=8.6, leading=11.4, textColor=colors.black)
S = {
 'h1': ParagraphStyle('h1', parent=base, fontName='Helvetica-Bold', fontSize=16, leading=19, textColor=GREEN, spaceAfter=6),
 'h2': ParagraphStyle('h2', parent=base, fontName='Helvetica-Bold', fontSize=11, leading=13.5, textColor=GREEN, spaceBefore=7, spaceAfter=3),
 'h3': ParagraphStyle('h3', parent=base, fontName='Helvetica-Bold', fontSize=9, leading=11.5, textColor=GREEN, spaceBefore=5, spaceAfter=2),
 'p': ParagraphStyle('p', parent=base, spaceAfter=4),
 'small': ParagraphStyle('small', parent=base, fontSize=7.2, leading=9.2, textColor=GREY),
 'cap': ParagraphStyle('cap', parent=base, fontSize=7.4, leading=9.4, textColor=GREY, spaceBefore=2, spaceAfter=6),
 'cell': ParagraphStyle('cell', parent=base, fontSize=7, leading=8.6),
 'cellb': ParagraphStyle('cellb', parent=base, fontName='Helvetica-Bold', fontSize=7, leading=8.6),
 'cellh': ParagraphStyle('cellh', parent=base, fontName='Helvetica-Bold', fontSize=7, leading=8.6, textColor=colors.white),
 'tiny': ParagraphStyle('tiny', parent=base, fontSize=5.9, leading=7.0),
 'tinyb': ParagraphStyle('tinyb', parent=base, fontName='Helvetica-Bold', fontSize=5.9, leading=7.0),
 'note': ParagraphStyle('note', parent=base, fontSize=8, leading=10.5, textColor=GREEN, backColor=LIGHT, borderPadding=(5,6,5,6), spaceBefore=4, spaceAfter=8),
 'cover_t': ParagraphStyle('cover_t', parent=base, fontName='Helvetica-Bold', fontSize=26, leading=30, textColor=colors.white),
 'cover_s': ParagraphStyle('cover_s', parent=base, fontSize=12, leading=15, textColor=colors.HexColor('#e8d9a8')),
 'cover_p': ParagraphStyle('cover_p', parent=base, fontSize=9, leading=12, textColor=colors.white),
}
def P(t, s='p'): return Paragraph(t, S[s])

def jpg(name, q=int(os.environ.get('PDF_JPG_Q', '82'))):
    src = B+name; dst = B+name.replace('.png', '.jpg')
    im = PILImage.open(src).convert('RGB'); mw = int(os.environ.get('PDF_MAX_W', '0'))
    if mw and im.width > mw: im = im.resize((mw, int(im.height*mw/im.width)), PILImage.LANCZOS)
    im.save(dst, 'JPEG', quality=q, optimize=True)
    return dst, im.size

def map_image(name, width=7.3*inch):
    path, (w, h) = jpg(name)
    return Image(path, width=width, height=width*h/w)

PAGE_W, PAGE_H = letter; M = 0.6*inch
def on_page(c, doc):
    c.saveState()
    c.setFillColor(GREEN); c.rect(0, PAGE_H-0.42*inch, PAGE_W, 0.42*inch, stroke=0, fill=1)
    c.setFillColor(colors.white); c.setFont('Helvetica-Bold', 8.5); c.drawString(M, PAGE_H-0.27*inch, 'BLACK MOUNTAIN RANCH  ·  LAND, CONSTRAINTS & PROGRAM FRAMEWORK')
    c.setFont('Helvetica', 7.5); c.drawRightString(PAGE_W-M, PAGE_H-0.27*inch, 'Lemuria Life Network  ·  Upper Ojai, Ventura County, California')
    c.setStrokeColor(RULE); c.line(M, 0.55*inch, PAGE_W-M, 0.55*inch)
    c.setFillColor(GREY); c.setFont('Helvetica', 6.8)
    c.drawString(M, 0.38*inch, 'Working draft · %s · Conceptual and subject to entitlement, CEQA and design review. No approval is implied. Parcel data: Ventura County GIS; terrain: USGS 3DEP; imagery: USDA NAIP.' % TODAY)
    c.drawRightString(PAGE_W-M, 0.38*inch, 'Page %d' % doc.page)
    c.restoreState()

def on_cover(c, doc):
    c.saveState(); c.setFillColor(GREEN); c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1); c.restoreState()

doc = BaseDocTemplate(B+'Black-Mountain-Ranch-Land-and-Program-Framework-2026-09-27.pdf', pagesize=letter, leftMargin=M, rightMargin=M, topMargin=0.65*inch, bottomMargin=0.75*inch,
                      title=DOCTITLE, author='Lemuria Life Network', subject='Land constraints and program framework for 63 parcels, Upper Ojai', creator='Sacred Rebel')
frame = Frame(M, 0.75*inch, PAGE_W-2*M, PAGE_H-0.65*inch-0.75*inch, id='f', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
cframe = Frame(M, M, PAGE_W-2*M, PAGE_H-2*M, id='c', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate(id='cover', frames=[cframe], onPage=on_cover), PageTemplate(id='body', frames=[frame], onPage=on_page)])

def tbl(data, widths, header=True, fs=None, zebra=True, valign='TOP'):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [('VALIGN',(0,0),(-1,-1),valign), ('LEFTPADDING',(0,0),(-1,-1),3), ('RIGHTPADDING',(0,0),(-1,-1),3), ('TOPPADDING',(0,0),(-1,-1),2), ('BOTTOMPADDING',(0,0),(-1,-1),2),
          ('LINEBELOW',(0,0),(-1,-1),0.25,RULE)]
    if header: st += [('BACKGROUND',(0,0),(-1,0),GREEN), ('LINEBELOW',(0,0),(-1,0),0.6,GREEN)]
    if zebra:
        for i in range(1 if header else 0, len(data)):
            if i % 2 == 0: st.append(('BACKGROUND',(0,i),(-1,i),LIGHT))
    t.setStyle(TableStyle(st)); return t

story = []

# ---------------- COVER
story += [Spacer(1, 0.9*inch), P('Black Mountain Ranch', 'cover_t'), P('Land, constraints &amp; program framework for 63 contiguous parcels', 'cover_s'), Spacer(1, 6),
          P('Lemuria Life Network  ·  Upper Ojai, Ventura County, California  ·  3,380 acres', 'cover_p'), Spacer(1, 14),
          map_image('m7_program.png', width=7.3*inch), Spacer(1, 10),
          P('This document puts the Black Mountain vision on the real ground: the actual 63 parcels, their terrain, hazards, water, habitat and zoning as recorded by Ventura County and the U.S. Geological Survey in September 2026. '
            'The program allocation on the map above is a first pass for discussion. Every element is conceptual and subject to entitlement, environmental review and design.', 'cover_p'), Spacer(1, 8),
          P('Working draft v0.1  ·  %s  ·  Prepared by Sacred Rebel for Lemuria Life Network' % TODAY, 'cover_p')]
story += [NextPageTemplate('body'), PageBreak()]

# ---------------- AT A GLANCE
story += [P('1. The land at a glance', 'h1'),
  P('Black Mountain Ranch is a single contiguous holding of 63 assessor parcels on the north face and crest of Sulphur Mountain, immediately south of State Route 150 (Ojai–Santa Paula Road) in Upper Ojai. '
    'It runs about 4 miles east–west and 3 miles north–south, from the valley floor at 740 ft to the ridge at 2,670 ft. The northern strip along the highway is flat former cropland; the middle is a broad band of oak-wooded benches and swales between 1,250 and 1,650 ft; the ridge and the Lion Canyon side to the south-west are steep chaparral and oak canyon.')]
g = [['Parcels', '63 (APN books 035-0-020, 035-0-030, 035-0-350)', 'Base zoning', 'OS-40 ac 2,684 ac · OS-160 ac 606 ac · OS-20 ac 69 ac · AE-40 ac 5 ac'],
     ['Area (assessor roll)', '3,380 ac (3,366 ac by GIS)', 'Voter-protected open space', 'SOAR: all 3,366 mapped ac (in force to 2050)'],
     ['Elevation', '742 – 2,672 ft', 'County overlays', 'Habitat Connectivity (HCWC) 2,713 ac · Dark Sky 326 ac · Scenic Resource 263 ac · TRU 326–606 ac'],
     ['Slope under 15 %', '526.2 ac (15.4% of parcel-summed slope cells)', 'Fire hazard', 'Very High (State Responsibility Area) on every parcel; burned 1929, 1962/63, 1979, 1985, 1992 per county layer'],
     ['Slope 15–30 %', '554.8 ac (16.2% of parcel-summed slope cells)', 'Ground hazards', 'Mapped landslides 1,155 ac · state EQ-landslide zone 2,368 ac · liquefaction 219 ac · FEMA 100-yr floodplain 71 ac'],
     ['Slope over 30 %', '2,334.8 ac (68.4% of parcel-summed slope cells)', 'Water', '13 mapped DWR well records (10 Active registry labels) · Upper Ojai groundwater basin under 559 ac · inside Casitas MWD boundary · no sewer district'],
     ['Contiguous benches under 20 %', '10 benches of 13–75 ac; largest 75 ac on 035-0-030-335', 'Habitat', 'Oak woodland 630 ac · steelhead critical habitat on 15 parcels · NWI wetlands on 45 parcels'],
     ['Road frontage', 'Hwy 150 on 7 parcels; Sulphur Mountain Rd on the ridge; Lion Canyon, Black Canyon, E Black Mountain fire roads and Utility Rd inside', 'Culture', 'Archaeological sensitivity: very sensitive 649 ac, sensitive 944 ac · 1 county Site of Merit point'],
     ['Energy', 'SCE 66 kV line crosses the south-west parcels', 'Assessed value (2026 roll)', 'Land $20.77 M + improvements $5.32 M = $26.09 M'],
     ['Oil &amp; gas', '6 plugged wells, 1 idle well (035-0-350-075)', 'Ag land inventory', 'Unique farmland 37 ac · Local importance 260 ac · grazing 3,055 ac']]
data = [[Paragraph(a,S['cellb']), Paragraph(b,S['cell']), Paragraph(c,S['cellb']), Paragraph(d,S['cell'])] for a,b,c,d in g]
story += [Spacer(1,4), tbl(data, [1.05*inch, 2.45*inch, 1.05*inch, 2.75*inch], header=False)]
story += [P('What this means in one paragraph', 'h2'),
  P('Parcel-summed DEM screening indicates 15.4% of classified slope cells are under 15% slope, not verified buildable land. The three classes sum to 3,415.8 ac versus 3,365.6 mapped ac; the 50.2 ac difference requires raster-mask/overlap reconciliation. Do not treat these sums as unique ranch areas. Prioritize terrain screening at: the highway strip (arrival, farm, village), the mid-mountain benches (estates, resort, healing, temple) and a few ridge and canyon sites (chalets, equestrian, pods). '
    'The rest — more than half the land — is steep, fire-prone and ecologically the most valuable; it works as sanctuary, trails and habitat credit, not as building ground. '
    'Zoning is the second shaping force: the mapped ranch is predominantly Open Space zoning with small Agricultural Exclusive portions; September 2026 parcel data shows SOAR coverage throughout. One home per legal lot, agriculture, ranching, trails, retreats, camps and interpretive uses are achievable through county permits; a hotel, a commercial village, a studio complex or a 200-home community are not, without a General Plan amendment that Ventura County voters would have to approve. '
    'Section 9 sets out that ladder honestly, and the program allocation in Section 8 screens potential Phase 1 uses; no authorization to start construction is established.'),
  P('How to read the maps: parcel labels are the last three digits of the APN. White labels are 035-0-030-xxx (and 020-010); yellow labels are 035-0-350-xxx. North is up; the scale bar is 1 km. Sources and methods are listed on the last page.', 'small')]
story += [PageBreak()]

# ---------------- MAP 1
story += [P('2. The ranch on the ground', 'h1'), map_image('m1_ranch.png'),
  P('Map 1 — The 63 parcels on 2022–24 USDA NAIP aerial imagery, with county roads and the county private-street layer. The grid of 40-acre squares is the original government-survey subdivision; the large 281-acre parcel (335) at the east end and the 610-acre parcel (010) at the west end are the two anchors.', 'cap'),
  P('Reading the aerial: the pale, cleared ground along Hwy 150 (parcels 055, 065, 075, 325, 345, 245) is former cropland and grazing at 4–12 % slope. The dark green mid-slope is coastal oak woodland, densest on 335, 095, 105, 125, 215 and the Lion Canyon lots. '
    'The ridge along Sulphur Mountain Road (145–195) is exposed chaparral at 2,000–2,200 ft with long views north over the Ojai Valley and south to the Santa Clara River valley. '
    'Lion Canyon, on the south-west, drains west toward the Ojai Valley through a steep oak and sycamore canyon; the 350-series parcels sit on both walls of it.')]
story += [PageBreak()]

# ---------------- MAP 2
story += [P('3. Zoning, overlays and SOAR', 'h1'), map_image('m2_zoning.png'),
  P('Map 2 — Ventura County zone designations and overlay zones (county Zone Designation and Overlay Zones layers, September 2026). Hatching shows overlays; the dashed orange line is the half-mile scenic-highway corridor of SR-150.', 'cap'),
  P('<b>Open Space, 40-acre minimum (OS-40)</b> covers 2,684 acres and 57 of the 63 parcels. <b>OS-160</b> applies to the 610-acre Black Canyon parcel (020-010). The three lots at the highway (325, 335 in part, 345) are <b>OS-20</b>; a sliver of 350-165/-175 is <b>AE-40</b> (Agricultural Exclusive). Three assessor parcels have roll areas below even the smallest mapped base-zone minimum applicable to them (approximately 11.43, 7.96 and 2.66 acres). This does not establish legal or illegal lot status. Neither an APN nor mapped zoning minimum establishes a dwelling entitlement or subdivision yield; obtain legal-lot, title, access, overlay and permit determinations from the County.'),
  P('<b>SOAR</b> (Save Open-space and Agricultural Resources, Measure C, 2016) covers the entire ranch. SOAR generally requires a countywide vote for a more intensive General Plan designation, subject to applicable initiative exceptions and County determination. This is the single most important fact for the long-range vision.'),
  P('<b>Overlays.</b> The Habitat Connectivity and Wildlife Corridor overlay (HCWC, 2,713 ac) adds standards for fencing, night lighting, and setbacks from streams and wildlife crossings, and requires that discretionary projects show they keep the corridor functional. The Scenic Resource Protection overlay (SRP, 263 ac along Hwy 150) and the scenic-highway corridor add design review for visibility from the road. The Dark Sky overlay (326 ac) restricts outdoor lighting. The TRU (Transportation and Recreation Use) overlay follows Sulphur Mountain Road across the ridge parcels. The ranch is not under a Williamson Act contract and is not in a city sphere or greenbelt.')]
story += [PageBreak()]

# ---------------- MAP 3
tr = sorted(rows, key=lambda r: -r['Largest bench <20% ac'])[:10]
bd = [['APN', 'Acres', 'Largest bench < 20 %', 'All ground < 20 %', 'Mean slope', 'Elev. mean', 'Nearest road', 'Proposed use']]
for r in tr:
    bd.append([r['APN'], f"{r['Roll acres']:.0f}", f"{r['Largest bench <20% ac']:.1f} ac", f"{r['Ac under 20% slope']:.1f} ac", f"{r['Mean slope %']} %", f"{r['Elev mean ft']:,} ft", r['Nearest public road'].title(), ROLE_OF[r['APN10']]['role']])
bd = [[Paragraph(str(c), S['cellh'] if i == 0 else S['cell']) for c in row] for i, row in enumerate(bd)]
story += [P('4. Terrain: where the buildable ground is', 'h1'), map_image('m3_terrain.png', width=6.2*inch),
  P('Map 3 — Slope classes from the USGS 3DEP 5-metre elevation model, 200-ft contours, county-mapped prominent ridgelines, and (white outline) every contiguous patch of ground under 20 % slope that is 5 acres or larger.', 'cap'),
  P('Slope is the first filter for anything with a foundation. County grading and hillside standards, fire-department access rules and simple cost make ground above 30 % impractical for buildings and roads; 15–30 % is workable for single homes and terraced uses; under 15 % is where farms, arenas, campuses and clusters belong. The table lists the ten parcels with the largest single benches.'),
  tbl(bd, [0.95*inch, 0.45*inch, 0.95*inch, 0.9*inch, 0.6*inch, 0.65*inch, 1.35*inch, 1.45*inch])]
story += [PageBreak()]

# ---------------- MAP 4
story += [P('5. Hazards', 'h1'), map_image('m4_hazards.png'),
  P('Map 4 — Wildfire perimeters from the county fire-history layer (older to recent), mapped landslide deposits (county geology), state seismic-hazard zones for earthquake-induced landslides and liquefaction, FEMA 100-year floodplain, mapped fault traces and the two nearest fire stations.', 'cap'),
  P('<b>Fire.</b> Every parcel is in the Very High Fire Hazard Severity Zone of the State Responsibility Area. The county layer records the 1929 Sulphur Mountain fire across most of the ranch and the Creek Road (1963, 1979), Black Mountain (1962, 1985), Ferndale (1985) and Sulphur Mountain (1992) fires on parts of it; the 2017 Thomas Fire perimeter is not in this layer and should be added from CAL FIRE. Practically: Chapter 7A ignition-resistant construction, 100-ft defensible space, fire-flow water storage, and two-way access that meets Ventura County Fire standards are baseline costs for every building site. Nearest stations are VCFD 21 (Ojai) and 20 (Upper Ojai), 1.1–4 km from the nearest parcels.'),
  P('<b>Ground.</b> Mapped landslide deposits cover 1,155 acres, concentrated on the Lion Canyon side and the ridge flanks; 2,368 acres fall in the state earthquake-induced-landslide zone, which triggers a geotechnical report for any habitable structure. The Lion Canyon fault and several unnamed traces cross the ranch; Alquist-Priolo setbacks apply only if a trace is zoned active, but a fault study is prudent for the estate sites. Liquefaction zoning (219 ac) and the 100-year floodplain (71 ac) are confined to the creek bottoms along Lion Canyon and the highway strip. Expansive soils are rated medium over 2,740 acres.')]
story += [PageBreak()]

# ---------------- MAP 5
story += [P('6. Water, energy and access', 'h1'), map_image('m5_water_access.png'),
  P('Map 5 — Surface water and NWI wetlands, DWR-registered water wells, CalGEM oil and gas wells, the SCE 66 kV transmission line, the Casitas MWD boundary, the DWR groundwater basin, county roads and the county private-street layer.', 'cap'),
  P('<b>Water.</b> Thirteen DWR well records are mapped in the ranch study, ten with Active registry status (not verified operation, yield or rights), clustered on the highway strip (065, 325, 335) and on 235/245 (five wells) and 115/215/285. Only the 559 acres nearest the highway lie over the Upper Ojai Valley groundwater basin; groundwater conditions beyond the mapped basin require hydrogeological investigation and yield tests. The whole ranch is inside the Casitas Municipal Water District boundary, but Casitas is allocation-limited and a will-serve letter is not automatic. There is no sewer district; wastewater is on-site (individual systems by zoning clearance; community or package systems by conditional use permit). Two mapped ponds (3.1 and 0.8 acres) are shown in the source layer; their current extent and relationship to the reported ranch lake are unverified.'),
  P('<b>Energy.</b> Southern California Edison\'s 66 kV line crosses the south-western parcels (350-055, -305, -315, -325, -335 at 0 m), which makes that corner the natural interconnection point for a ranch microgrid. Rooftop and accessory ground-mounted solar with batteries are exempt or zoning-clearance uses at every cluster.'),
  P('<b>Access.</b> Seven parcels front SR-150. Sulphur Mountain Road (county) runs along the ridge; Lion Canyon, Black Canyon and E Black Mountain fire roads and the Utility Road form the internal network. All internal roads would need to be brought to fire-department standard (width, grade, turnouts, surfacing) for any new occupancy. The idle oil well on 350-075 (API 0411101380) and the six plugged wells require CalGEM review before building nearby.')]
story += [PageBreak()]

# ---------------- MAP 6
story += [P('7. Habitat and culture', 'h1'), map_image('m6_habitat.png'),
  P('Map 6 — Vegetation (county WHR 2008), Southern California steelhead critical habitat (NOAA), generalised CNDDB rare-species occurrences, county archaeological-sensitivity classes, cultural heritage points and prominent ridgelines.', 'cap'),
  P('<b>Oak woodland</b> covers about 630 acres, most of it on the 281-acre home parcel and the mid-slope benches — exactly where the estates, resort and healing campus want to be. The county Tree Protection Ordinance protects native oaks above 9.5 inches in circumference; siting within the woodland must work around the trees rather than through them, which is also the right design for fire and for the HCWC overlay.'),
  P('<b>Steelhead.</b> Lion Canyon Creek and its tributaries are designated critical habitat for the endangered Southern California steelhead on 15 parcels; the CNDDB also records California red-legged frog and the late-flowered mariposa lily. Any work in or beside the creeks (road crossings, pond enlargement, water diversions) brings CDFW streambed-alteration and, potentially, federal consultation. The realistic water-and-recreation program uses the existing ponds, not a new central lake.'),
  P('<b>Archaeology and culture.</b> The county rates 649 acres as very sensitive and 944 acres as sensitive for archaeological resources, concentrated along the creek terraces and the highway strip. A records search and, for the sensitive areas, a Phase 1 survey with tribal consultation (AB 52) will be required for discretionary permits; the Indigenous Wisdom Center program should be developed with the Barbareño/Ventureño Chumash from the start. One county Cultural Heritage "Site of Merit" point falls on parcel 055. Seven parcels carry county-mapped prominent ridgelines, where structures must stay below the skyline.')]
story += [PageBreak()]

# ---------------- SECTION 8: PROGRAM
story += [P('8. From the concept boards to the ground: a first-pass program allocation', 'h1'),
  P('The Lemuria Life Network concept boards describe seventeen program elements across 63 conceptual lots. Those boards were drawn on an illustrative lot pattern; the real ranch is an east–west band of 40-acre survey squares with the buildable ground concentrated in a few places (Section 4). '
    'The allocation below re-places each program element onto the real parcels, using four rules in order: (1) the largest gentle benches go to the uses that need footprint — farm, studios, resort, healing campus; (2) uses that need the public go to the highway strip; (3) the steep, oak- and creek-rich land becomes sanctuary and trails; (4) every allocation must have an achievable permit path under today\'s Open Space zoning for its Phase 1 form. Letters on the map match the table.'),
  map_image('m7_program.png'),
  P('Map 7 — Proposed program by parcel (for discussion). Colours show the lead use of each parcel; most parcels also carry trails, habitat and, where the concept calls for it, a potential dwelling subject to legal-lot and permit review.', 'cap')]
story += [PageBreak()]
pd = [['', 'Program element', 'Concept lots', 'Real parcels (035-0-…)', 'Acres', 'Gentle ground', 'Why here / key constraints', 'Permit path today (OS zone, Sec. 8105-4)']]
for gp in program:
    pl = ', '.join(p[4:7]+'-'+p[7:] for p in gp['parcels'])
    pd.append([gp['id'], gp['role'], gp['lots'], pl, f"{gp['acres']:,}", f"{gp['ac_under20']:.0f} ac (largest bench {gp['bench_max']:.0f} ac)", gp['note'], gp['permit']])
pdd = []
for i, row in enumerate(pd):
    if i == 0: pdd.append([Paragraph(c, S['cellh']) for c in row])
    else:
        cells = [Paragraph(row[0], S['cellb']), Paragraph(row[1], S['cellb'])] + [Paragraph(c, S['tiny']) for c in row[2:]]
        pdd.append(cells)
def prog_table(lo, hi):
    tt = tbl([pdd[0]] + pdd[1+lo:1+hi], [0.22*inch, 0.95*inch, 0.5*inch, 1.05*inch, 0.4*inch, 0.75*inch, 1.9*inch, 1.53*inch], zebra=False)
    sty = [('BACKGROUND',(0,i+1),(0,i+1), colors.HexColor(gp['color'])) for i, gp in enumerate(program[lo:hi])]
    sty += [('TEXTCOLOR',(0,1),(0,-1), colors.white)]
    tt.setStyle(TableStyle(sty)); return tt
t = prog_table(0, 9); t2 = prog_table(9, 18)
story += [P('Program allocation table', 'h2'),
  P('Acres are assessor roll acres. "Gentle ground" is the area under 20 % slope from the 5-m elevation model; the largest single bench is the biggest contiguous patch of it. Permit levels: E = exempt, ZC = zoning clearance (ministerial), PD = planned development permit, CUP = conditional use permit (discretionary, public hearing, CEQA). "Not permitted" means the use is not listed for the OS zone in Sec. 8105-4 of the Non-Coastal Zoning Ordinance (9-16-25 edition) and would need a rezone.', 'small'), t, PageBreak(), P('Program allocation table (continued)', 'h2'), t2]
story += [PageBreak()]

# ---------------- SECTION 9: ENTITLEMENT REALITY
story += [P('9. Entitlement reality: what the Open Space zone allows', 'h1'),
  P('The table below is read directly from the county\'s permitted-use matrix for the OS zone (Ventura County Non-Coastal Zoning Ordinance, Sec. 8105-4, 9-16-25 edition). It is the honest test for every element of the vision. Three tiers follow from it.')]
lad = [['Use', 'OS zone', 'Notes'],
 ['Single-family dwelling, one per legal lot', 'ZC', '63 assessor parcels are not 63 confirmed legal lots. No dwelling or subdivision yield is established; discretionary review may apply.'],
 ['Accessory dwelling unit / junior ADU', 'Ministerial', 'State law (Gov. Code 66310 et seq.); one ADU + one JADU per lot with a dwelling.'],
 ['Farmworker / animal-caretaker dwelling units, up to 4 per lot', 'ZC', 'Requires bona-fide agricultural or animal operation on the lot; farmworker housing complex: PD.'],
 ['Two-family or multifamily dwellings', 'Not permitted', 'No apartments, townhomes or cohousing blocks in OS.'],
 ['Short-term rental (meeting Sec. 8107-27), homeshare, home occupation', 'E / E / ZC', 'Estate and pod homes can host guests under the county STR rules.'],
 ['Bed-and-breakfast inn', 'CUP', 'Owner-occupied, limited rooms.'],
 ['Retreat (with or without sleeping facilities), camp, campground, RV park', 'CUP', 'This is the legal form of the "resort" in Phase 2: retreat lodging, glamping, camps.'],
 ['Hotel, motel, resort, conference centre', 'Not permitted', 'Commercial-zone uses; the 300-room resort needs a rezone and a SOAR vote.'],
 ['Geothermal / mineral spa, with or without accessory eating establishment', 'CUP', ''],
 ['Crops, orchards, apiculture; ag structures up to 20,000 sq ft; food processing up to 20,000 sq ft', 'E / ZC / ZC', 'Winery up to 2,000 sq ft ZC; larger or with tasting: CUP. Agricultural promotional uses (tours, farm dinners): CUP.'],
 ['Horses per Art. 7; equestrian centre', 'E / CUP', ''],
 ['Natural park and trails; buildings within a natural park', 'ZC / PD', ''],
 ['Interpretive centre; botanic garden / arboretum', 'CUP / CUP', 'Legal form for the Indigenous Wisdom Center and the healing gardens.'],
 ['Assembly uses (places of worship), schools, colleges, hospitals, libraries, care of 7+', 'Not permitted', 'The temple must be framed as accessory to a retreat CUP or as a private structure; partner "schools" as retreat/interpretive uses.'],
 ['Filming: occasional / temporary / permanent facility', 'ZC-ZCW / CUP / CUP', 'Sound stages and a backlot as a studio complex: not an OS use.'],
 ['Accessory solar and batteries; renewable energy production and energy storage facilities', 'E / CUP', ''],
 ['Wireless communication facility (stealth up to 40 ft / larger)', 'ZC / CUP', ''],
 ['Water well for on-site use; private water system up to 4 / 5+ connections; individual septic; community wastewater', 'E / ZC / CUP / ZC / CUP', ''],
 ['Outdoor events meeting Sec. 8107-46.3 / other', 'E / CUP', 'Weddings, festivals and gatherings beyond the by-right thresholds need a CUP.'],
 ['Oil and gas exploration and production; mining', 'CUP / CUP', 'Existing wells are under CalGEM jurisdiction.']]
ld = [[Paragraph(c, S['cellh'] if i == 0 else (S['cellb'] if j == 1 else S['cell'])) for j, c in enumerate(row)] for i, row in enumerate(lad)]
story += [tbl(ld, [2.75*inch, 0.95*inch, 3.6*inch])]
story += [P('Three tiers', 'h2'),
  P('<b>Tier 1 — potential lower-intensity permit pathway, not approved.</b> The founders\' compound on the home parcel (existing residence, ADU, JADU, farmworker units), one home per lot on the chosen estate, pod and chalet parcels, the market farm and orchards on 065/245, horses and trails, rooftop solar and wells. Phase 1 remains subject to legal lot, existing use, access, water, overlay, environmental and permit determinations; even a single dwelling may require discretionary review.'),
  P('<b>Tier 2 — potential discretionary permit pathway; scope, CEQA, hearing and schedule to be determined.</b> Retreat lodging and spa on 095/085, the healing campus on 105, the retreat centre on 135/185, the interpretive centre and ceremonial grounds on 115, the equestrian centre, botanic healing gardens, farm events and tastings, a permanent filming facility on 055, the energy hub and any community water or wastewater system. Permit bundling, environmental review scope and schedule require County confirmation.'),
  P('<b>Tier 3 — requires a General Plan amendment, rezone and a countywide SOAR vote (multi-year, uncertain).</b> A hotel of any size, a commercial village with shops and dining, a studio complex with stages and backlot, more than one dwelling per lot beyond ADUs and farmworker housing, and therefore the "200+ residences" and "300 rooms" on the boards. The document treats these as a long-range option, not a plan of record, and phases the land so that Tiers 1 and 2 stand on their own.'),
  P('Not verified here and needed next: the specific development standards of the HCWC, SRP and DKS overlays (Sec. 8109), the Ojai Valley Area Plan policies for Upper Ojai, the county\'s current interpretation of "retreat" capacity, Casitas MWD service terms, and Ventura County Fire access requirements. A pre-application meeting with the Planning Division is the right next step before any of the allocation is drawn in detail.', 'note')]
story += [PageBreak()]

# ---------------- SECTION 10: PARCEL TABLE
story += [P('10. The 63 parcels', 'h1'),
  P('One line per assessor parcel. Slope acres are from the 5-m elevation model; wells are DWR-registered water wells (Active registry labels in brackets); "Hwy 150" is the distance from the parcel to SR-150. Class A = bench of 5 acres or more and a mapped road within 300 m; B = bench of 2 acres or more and road within 800 m; C = the rest. "Prog." is the program letter from Section 8. The full 74-column dataset is in the companion workbook.', 'small')]
hdr = ['APN', 'Acres', 'Zone', 'Elev. mean ft', 'Slope <15 / 15–30 / >30 (ac)', 'Largest bench ac', 'Hwy 150', 'Nearest road', 'Wells (registry Active)', 'Oak ac', 'Flags', 'Class', 'Prog.']
pt = [[Paragraph(h, S['cellh']) for h in hdr]]
def flags(r):
    f = []
    if r['FEMA 100-yr flood']: f.append('flood')
    if r['Mapped landslide ac'] >= 10: f.append('slide %d' % r['Mapped landslide ac'])
    if r['Critical habitat']: f.append('steelhead')
    if 'Idle' in r['Oil/gas wells on parcel']: f.append('idle O&G well')
    elif r['Oil/gas wells on parcel'] not in ('0', ''): f.append('plugged O&G')
    if r['Prominent ridgeline on parcel m']: f.append('ridgeline')
    if 'Very Sensitive' in r['Archaeological sensitivity']: f.append('arch VS')
    if r['Cultural heritage sites on parcel']: f.append('site of merit')
    return ', '.join(f)
for r in sorted(rows, key=lambda r: r['APN']):
    w = r['DWR water wells on parcel']; m = re.match(r'(\d+)', w); n = int(m.group(1)) if m else 0
    wells = f"{n}" + (f" ({w.count('(Active)')})" if n else '')
    pt.append([Paragraph(r['APN'], S['tinyb']), Paragraph(f"{r['Roll acres']:.0f}", S['tiny']), Paragraph(r['Base zone / min lot'].replace(' ac','').replace(', ', '/'), S['tiny']),
               Paragraph(f"{r['Elev mean ft']:,}", S['tiny']), Paragraph(f"{r['Ac slope <15%']:.0f} / {r['Ac slope 15-30%']:.0f} / {r['Ac slope >30%']:.0f}", S['tiny']),
               Paragraph(f"{r['Largest bench <20% ac']:.1f}", S['tiny']), Paragraph(f"{r['Distance to Hwy 150 m']:,} m", S['tiny']),
               Paragraph(r['Nearest public road'].title().replace(' M)', ' m)'), S['tiny']), Paragraph(wells, S['tiny']), Paragraph(f"{r['Oak woodland ac']:.0f}", S['tiny']),
               Paragraph(flags(r), S['tiny']), Paragraph(r['Screening class'][0], S['tinyb']), Paragraph(ROLE_OF[r['APN10']]['id'], S['tinyb'])])
t = tbl(pt, [0.8*inch, 0.38*inch, 0.55*inch, 0.42*inch, 0.9*inch, 0.45*inch, 0.5*inch, 1.0*inch, 0.4*inch, 0.35*inch, 0.95*inch, 0.3*inch, 0.3*inch])
story += [t]
story += [PageBreak()]

# ---------------- SECTION 11: NEXT STEPS, GAPS, SOURCES
story += [P('11. Next steps, data gaps and sources', 'h1'), P('Recommended next steps (in order)', 'h2')]
steps = ['Pre-application meeting with Ventura County Planning (Resource Management Agency) to confirm the permit ladder in Section 9, the treatment of retreats and interpretive centres, and the overlay standards.',
 'Ventura County Fire Department consultation on access, water storage and defensible space for the Phase 1 sites — this sets road and tank budgets before any design.',
 'Water: confirm identities, conditions and rights of the mapped well records before authorized pump tests, a hydrogeologic study of the bedrock parcels, and a Casitas MWD will-serve enquiry.',
 'Boundary and topographic survey of the Phase 1 parcels (335, 065, 245, 325, 345, 095, 115); 5-m public terrain is enough for planning, not for design.',
 'Geotechnical and fault reconnaissance for the home parcel and the estate sites in the state EQ-landslide zone.',
 'Biological constraints survey (oak inventory, steelhead habitat, CRLF, mariposa lily) and an archaeological records search with tribal consultation for the highway strip and creek terraces.',
 'CalGEM file review for the idle well on 350-075 and the plugged wells; SCE interconnection enquiry for the 66 kV corridor.',
 'Title review against the September 2026 title report: easements for the fire roads, the SCE corridor, Sulphur Mountain Road and any water rights.',
 'Only then: schematic site plans for the Tier 1 sites and a master CUP strategy for Tier 2.']
story += [P('<br/>'.join(f'{i+1}. {s}' for i, s in enumerate(steps)))]
story += [P('Known gaps in this document', 'h2'),
  P('The county fire-history layer does not include the 2017 Thomas Fire. The county vegetation layer is from 2008 and predates that fire; oak acreages are therefore indicative. The county private-street layer shows ranch roads but not their condition or width. The overlay-zone standards (Sec. 8109) and the Ojai Valley Area Plan text were not reviewed line by line. Terrain is 5-m public LiDAR-derived data; benches under about 1 acre are not reliable. No field visit informed this draft. Owner of record is deliberately omitted.')]
story += [P('Sources', 'h2'),
  P('Ventura County GIS (maps.ventura.org/arcgis): Parcels; Land Use — General Plan, Area Plans, Zone Designation; Overlay Zones (HCWC, Dark Sky, Scenic, TRU); Regulatory Boundaries (SOAR, Greenbelts, LCA); CAL FIRE hazard severity; Planning hazards (fire history, slope, transmission); CalFire SRA; FEMA floodplain; Hazards (faults, expansive soils, landslides, EQ-induced landslides, liquefaction); Transportation (road centerlines, private streets); Sewer and Water Districts; Groundwater basins and GSAs; Planning resources (archaeological sensitivity, cultural heritage, DOGGR/CalGEM wells, scenic highways, oil fields, paleontology, ridgelines, water wells); surface water; Biological (CNDDB, critical habitat, WHR vegetation 2008, NWI wetlands); Natural Resources (farmland inventory 2020, SSURGO soils); Critical facilities (fire stations). Retrieved 27 September 2026.', 'small'),
  P('U.S. Geological Survey 3DEP 1/3-arc-second elevation (5-m export, EPSG:3310) for slope, contours, benches and hillshade. USDA NAIP orthoimagery via USGS National Map (public domain). Ventura County Non-Coastal Zoning Ordinance, 9-16-25 edition, Sec. 8105-4 permitted-use matrix (OS column) and Art. 7. Ventura County Assessor roll values as carried in the county parcel layer. Lemuria Life Network concept boards (September 2026) for the program elements and lot roles.', 'small'),
  P('Method: all layers were reprojected to California Albers (EPSG:3310); overlapping polygons were unioned per class before area was measured, so acreages do not double count; slope was computed from the elevation grid with a 3×3 gradient; benches are contiguous cells under 20 % slope. Companion file: Black-Mountain-Ranch-63-parcels-2026-09-27.xlsx (74 columns per parcel).', 'small')]

doc.build(story)
import os
print('PDF bytes', os.path.getsize(B+'Black-Mountain-Ranch-Land-and-Program-Framework-2026-09-27.pdf'))
