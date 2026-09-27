
import sys, json, numpy as np
from mapbase import *
from scipy import ndimage

ROADNAMES = {'OJAI SANTA PAULA RD':'Hwy 150 · Ojai–Santa Paula Rd','SULPHUR MOUNTAIN RD':'Sulphur Mountain Rd','LION CANYON FIRE RD':'Lion Canyon Fire Rd',
             'BLACK CANYON FIRE RD':'Black Canyon Fire Rd','HAPPY VALLEY SCHOOL RD':'Happy Valley School Rd','UTILITY RD':'Utility Rd','E BLACK MOUNTAIN FIRE RD':'E Black Mountain Fire Rd'}

def roads_layer(ax, county=True, private=True, lab=True, col='white'):
    R = load('roads')
    if county: lines(ax, [g for g,p in R], colors=col, linewidths=0.9, zorder=8)
    if private:
        PS = load('private_streets'); lines(ax, [g for g,p in PS], colors='#ffe066', linewidths=0.55, linestyles=(0,(3,2)), zorder=8)
    if lab: road_labels(ax, R, dict(ROADNAMES), color=col)
    return R

def m1():
    f, ax = fig(); base(ax, 'naip')
    roads_layer(ax)
    parcels_outline(ax); ranch_outline(ax)
    h = [Line2D([],[],color='#ffd600',lw=1.6,label='Black Mountain Ranch (63 parcels, 3,380 ac)'),
         Line2D([],[],color='white',lw=0.8,label='Parcel line · label = last 3 digits of APN\n(white: 035-0-030-xxx / 020-010, yellow: 035-0-350-xxx)'),
         Line2D([],[],color='white',lw=1.0,label='Public / county road'),
         Line2D([],[],color='#ffe066',lw=0.7,ls='--',label='Private street / ranch road (county layer)')]
    legend(ax, h, loc='lower right'); scalebar(ax); north(ax)
    save(f, 'm1_ranch.png')

def m2():
    f, ax = fig(); base(ax, 'hill_light')
    Z = load('zoning')
    ZC = {'OS-40 ac':'#cfe8c2','OS-160 ac':'#8fbf84','OS-20 ac':'#eaf5dc','AE-40 ac':'#f2dcae'}
    for g, p in Z:
        bz = (p.get('base_zone') or '').strip(); z = p.get('zone') or ''
        col = ZC.get(bz, '#dddddd')
        gg = g.intersection(RANCH)
        if gg.is_empty: continue
        fill(ax, gg, facecolor=col, edgecolor='none', alpha=0.85, zorder=2)
    srp = unary_union([g for g,p in Z if 'SRP' in (p.get('zone') or '')]).intersection(RANCH)
    fill(ax, srp, facecolor='none', edgecolor='#8b1a1a', hatch='\\\\\\\\', lw=0, zorder=3)
    hc = unary_union([g for g,p in load('ov_hcc')]).intersection(RANCH)
    fill(ax, hc, facecolor='none', edgecolor='#1f6f8b', hatch='////', lw=0, zorder=3)
    dk = unary_union([g for g,p in load('ov_darksky')]).intersection(RANCH)
    fill(ax, dk, facecolor='none', edgecolor='#333', hatch='..', lw=0, zorder=3)
    tru = unary_union([g for g,p in load('ov_tru')]).intersection(RANCH)
    lines(ax, [tru], colors='#6a1b9a', linewidths=1.2, zorder=5)
    sc = unary_union([g for g,p in load('scenic_hwy')])
    lines(ax, [sc.boundary.intersection(CLIP)], colors='#e65100', linewidths=0.9, linestyles=(0,(4,2)), zorder=5)
    roads_layer(ax, private=False, col='#222')
    parcels_outline(ax, color='#333', lw=0.5, label_color='#111'); ranch_outline(ax, color='#b8860b', lw=1.4)
    h = [Patch(facecolor='#cfe8c2', label='OS-40 ac  Open Space, 40-acre minimum (2,684 ac)'),
         Patch(facecolor='#8fbf84', label='OS-160 ac  Open Space, 160-acre minimum (606 ac)'),
         Patch(facecolor='#eaf5dc', label='OS-20 ac  Open Space, 20-acre minimum (69 ac)'),
         Patch(facecolor='#f2dcae', label='AE-40 ac  Agricultural Exclusive (5 ac)'),
         Patch(facecolor='none', edgecolor='#1f6f8b', hatch='////', label='HCWC  Habitat Connectivity & Wildlife Corridor overlay (2,713 ac)'),
         Patch(facecolor='none', edgecolor='#8b1a1a', hatch='\\\\\\\\', label='SRP  Scenic Resource Protection overlay (263 ac)'),
         Patch(facecolor='none', edgecolor='#333', hatch='..', label='DKS  Dark Sky overlay (326 ac)'),
         Line2D([],[],color='#6a1b9a',lw=1.2,label='TRU  Transportation & Recreation overlay (county overlay layer)'),
         Line2D([],[],color='#e65100',lw=0.9,ls='--',label='Hwy 150 scenic-highway ½-mile corridor'),
         Patch(facecolor='none', edgecolor='none', label='SOAR (voter-protected Open Space): all 3,366 mapped ac')]
    legend(ax, h, loc='lower right', title='Zoning & overlays (county GIS, Sep 2026)', fs=4.6); scalebar(ax, color='black'); north(ax, color='black')
    save(f, 'm2_zoning.png')

def m3():
    f, ax = fig(); base(ax, 'none')
    z = dem(); s = slope_pct(); hs = hillshade().astype('float32')
    cols = {0:(0.35,0.72,0.35), 1:(0.95,0.85,0.35), 2:(0.86,0.42,0.35)}
    cls = np.where(s<15,0,np.where(s<30,1,2)).astype('uint8')
    lut = np.array([cols[0], cols[1], cols[2]], dtype='float32')
    img = (np.clip(lut[cls]*(0.45+0.65*hs[...,None]), 0, 1)*255).astype('uint8'); del lut
    ax.imshow(img, extent=dem_extent(), zorder=1, interpolation='bilinear')
    zf = z*FT; xs = np.linspace(dmeta['x0'], dmeta['x1'], z.shape[1]); ys = np.linspace(dmeta['y1'], dmeta['y0'], z.shape[0])
    zs = ndimage.gaussian_filter(zf, 1.5)
    cs = ax.contour(xs, ys, zs, levels=np.arange(600, 2400, 200), colors='#3a2a10', linewidths=0.3, alpha=0.85, zorder=3)
    ax.clabel(cs, levels=np.arange(1000, 2400, 400), fontsize=3.4, fmt='%d ft', inline=True, inline_spacing=2)
    m20 = s < 20
    lab, n = ndimage.label(m20)
    sizes = ndimage.sum(m20, lab, range(1, n+1))*(dmeta['res']**2)/4046.8564224
    keep = np.isin(lab, [i+1 for i,a in enumerate(sizes) if a >= 5]).astype('float32'); del lab, m20
    ax.contour(xs, ys, keep, levels=[0.5], colors='white', linewidths=0.7, zorder=5)
    rl = [g for g,p in load('ridgelines')]; lines(ax, rl, colors='#6a1b9a', linewidths=1.4, zorder=6)
    roads_layer(ax, private=True, lab=True, col='#f4f4f4')
    parcels_outline(ax, color='white', lw=0.5); ranch_outline(ax)
    h = [Patch(facecolor=cols[0], label='Slope under 15 %  (705 ac)'), Patch(facecolor=cols[1], label='Slope 15–30 %  (812 ac)'), Patch(facecolor=cols[2], label='Slope over 30 %  (1,891 ac)'),
         Line2D([],[],color='white',lw=0.8,label='Contiguous bench under 20 % slope, ≥ 5 ac'),
         Line2D([],[],color='#3a2a10',lw=0.4,label='Contours, 200 ft (USGS 3DEP, 5 m)'),
         Line2D([],[],color='#6a1b9a',lw=1.4,label='County-mapped prominent ridgeline')]
    legend(ax, h, loc='lower right', title='Terrain'); scalebar(ax); north(ax)
    save(f, 'm3_terrain.png')

def m4():
    f, ax = fig(); base(ax, 'hill_light')
    FH = load('fire_hist')
    import matplotlib.cm as cm
    yrs = []
    for g,p in FH:
        lab = str(p.get('FULL_LABEL') or p.get('NAME') or ''); 
        import re; m = re.search(r'(19|20)\d\d', lab + ' ' + str(p.get('DECADE') or ''))
        yrs.append(int(m.group(0)) if m else 1950)
    order = sorted(range(len(FH)), key=lambda i: yrs[i])
    for i in order:
        g,p = FH[i]; y = yrs[i]
        t = (y-1950)/(2026-1950)
        fill(ax, g, facecolor=cm.YlOrRd(0.25+0.7*t), edgecolor='none', alpha=0.45, zorder=2)
    ls = unary_union([g for g,p in load('landslide')]); fill(ax, ls, facecolor='#8d6e63', edgecolor='#4e342e', lw=0.3, alpha=0.75, zorder=4)
    le = unary_union([g for g,p in load('landslide_eq')]); fill(ax, le, facecolor='none', edgecolor='#4e342e', hatch='////', lw=0, zorder=4)
    lq = unary_union([g for g,p in load('liquefaction')]); fill(ax, lq, facecolor='none', edgecolor='#0277bd', hatch='xxxx', lw=0, zorder=4)
    fl = unary_union([g for g,p in load('flood100')]); fill(ax, fl, facecolor='#1e88e5', edgecolor='none', alpha=0.7, zorder=5)
    FA = load('faults'); lines(ax, [g for g,p in FA], colors='#d50000', linewidths=1.2, zorder=6)
    done=set()
    for g,p in FA:
        n = (p.get('name') or '').strip().title()
        if n and n not in done and g.intersects(RANCH):
            c = g.interpolate(0.5, normalized=True); ax.text(c.x, c.y+60, n, fontsize=4.2, color='#d50000', ha='center', zorder=12, path_effects=[pe.withStroke(linewidth=1.2, foreground='white')]); done.add(n)
    FS = load('fire_stations', clip=False)
    for g,p in FS:
        if CLIP.buffer(1500).contains(g):
            ax.plot(g.x, g.y, marker='s', ms=4, color='#b71c1c', mec='white', zorder=12); ax.text(g.x+80, g.y, str(p.get('FULL_LABEL') or p.get('STATION_LA') or 'Fire station'), fontsize=4.2, color='#b71c1c', va='center', zorder=12)
    roads_layer(ax, private=False, col='#222')
    parcels_outline(ax, color='#333', lw=0.5, label_color='#111'); ranch_outline(ax, color='#b8860b', lw=1.4)
    h = [Patch(facecolor=cm.YlOrRd(0.35), alpha=0.6, label='Wildfire perimeter, older (county fire history)'),
         Patch(facecolor=cm.YlOrRd(0.9), alpha=0.6, label='Wildfire perimeter, recent'),
         Patch(facecolor='#8d6e63', label='Mapped landslide deposit (1,155 ac)'),
         Patch(facecolor='none', edgecolor='#4e342e', hatch='////', label='State EQ-induced landslide zone'),
         Patch(facecolor='none', edgecolor='#0277bd', hatch='xxxx', label='State liquefaction zone'),
         Patch(facecolor='#1e88e5', alpha=0.7, label='FEMA 100-yr floodplain (71 ac)'),
         Line2D([],[],color='#d50000',lw=1.2,label='Mapped fault trace'),
         Line2D([],[],marker='s',color='#b71c1c',lw=0,ms=4,label='Fire station'),
         Patch(facecolor='none', edgecolor='none', label='Fire hazard severity: VERY HIGH (State Responsibility Area) on all 63 parcels')]
    legend(ax, h, loc='lower right', title='Hazards', fs=4.6); scalebar(ax, color='black'); north(ax, color='black')
    save(f, 'm4_hazards.png')

def m5():
    f, ax = fig(); base(ax, 'naip', dim=0.25)
    st = unary_union([g for g,p in load('streams_clip')]); fill(ax, st, facecolor='#4fc3f7', edgecolor='none', alpha=0.9, zorder=3)
    W = load('wetlands')
    ponds = [g for g,p in W if 'Pond' in str(p.get('ATTRIBUTE','')) or str(p.get('ATTRIBUTE','')).startswith('PUB')]
    others = [g for g,p in W if g not in ponds]
    fill(ax, unary_union(others), facecolor='#26c6da', edgecolor='none', alpha=0.6, zorder=3)
    if ponds: fill(ax, unary_union(ponds), facecolor='#1565c0', edgecolor='white', lw=0.4, zorder=4)
    for g,p in load('water_wells'):
        if RANCH.buffer(50).contains(g):
            act = 'Active' in str(p.get('STATUS',''))
            ax.plot(g.x, g.y, marker='^', ms=4.5 if act else 3.5, color='#00e5ff' if act else '#80deea', mec='black', mew=0.4, zorder=10)
    for g,p in load('doggr'):
        if RANCH.buffer(50).contains(g):
            stt = str(p.get('STATUS','')); col = '#ff1744' if 'Idle' in stt else 'black'
            ax.plot(g.x, g.y, marker='x', ms=5, color=col, mew=1.2, zorder=10)
    tl = [g for g,p in load('transmission')]; lines(ax, tl, colors='#ff00ff', linewidths=1.6, zorder=9)
    for g in tl:
        c = g.interpolate(0.35, normalized=True); ax.text(c.x, c.y+80, 'SCE 66 kV line', fontsize=4.6, color='#ff80ff', ha='center', zorder=12, path_effects=[pe.withStroke(linewidth=1.2, foreground='black')])
    cas = unary_union([g for g,p in load('water_casitas')]); lines(ax, [cas.boundary.intersection(CLIP)], colors='#ffeb3b', linewidths=1.2, linestyles=(0,(5,3)), zorder=9)
    gw = load('gw_basin')
    for g,p in gw:
        lines(ax, [g.boundary.intersection(CLIP)], colors='#b2ff59', linewidths=1.0, linestyles=(0,(2,2)), zorder=9)
        c = g.intersection(CLIP).representative_point(); ax.text(c.x, c.y, str(p.get('BASIN_NAME','')).title()+' basin', fontsize=4.4, color='#b2ff59', ha='center', zorder=12, path_effects=[pe.withStroke(linewidth=1.2, foreground='black')])
    roads_layer(ax)
    parcels_outline(ax, lw=0.5); ranch_outline(ax)
    h = [Patch(facecolor='#4fc3f7', label='Stream / surface water (county)'), Patch(facecolor='#26c6da', alpha=0.6, label='NWI wetland / riparian'), Patch(facecolor='#1565c0', label='Pond (NWI)'),
         Line2D([],[],marker='^',color='#00e5ff',mec='black',lw=0,ms=5,label='Water well, active (DWR)'), Line2D([],[],marker='^',color='#80deea',mec='black',lw=0,ms=4,label='Water well, other status'),
         Line2D([],[],marker='x',color='black',lw=0,ms=5,label='Oil/gas well, plugged (CalGEM)'), Line2D([],[],marker='x',color='#ff1744',lw=0,ms=5,label='Oil/gas well, idle'),
         Line2D([],[],color='#ff00ff',lw=1.6,label='SCE 66 kV transmission line'), Line2D([],[],color='#ffeb3b',lw=1.2,ls='--',label='Casitas MWD boundary'), Line2D([],[],color='#b2ff59',lw=1.0,ls=':',label='DWR groundwater basin'),
         Line2D([],[],color='white',lw=1.0,label='County road'), Line2D([],[],color='#ffe066',lw=0.7,ls='--',label='Private street / ranch road')]
    legend(ax, h, loc='lower right', title='Water, energy & access', fs=4.6); scalebar(ax); north(ax)
    save(f, 'm5_water_access.png')

def m6():
    f, ax = fig(); base(ax, 'hill_light')
    V = load('veg2008')
    groups = {'oak':('#2e7d32',['Oak','Hardwood']), 'rip':('#00897b',['Riparian']), 'chap':('#c5b358',['Chaparral','Chamise','Scrub']), 'grass':('#f5e6a3',['Grassland']), 'crop':('#e0c9a6',['Cropland','Orchard','Vineyard'])}
    for key,(col,words) in groups.items():
        gs = [g for g,p in V if any(w.lower() in str(p.get('whrtype','')).lower() for w in words)]
        if gs: fill(ax, unary_union(gs).intersection(RANCH), facecolor=col, edgecolor='none', alpha=0.7, zorder=2)
    ch = unary_union([g for g,p in load('crit_hab')]).intersection(RANCH); fill(ax, ch, facecolor='none', edgecolor='#1565c0', hatch='////', lw=0, zorder=4); lines(ax,[ch], colors='#1565c0', linewidths=0.8, zorder=4)
    cn = [g for g,p in load('cnddb')]; lines(ax, cn, colors='#6a1b9a', linewidths=1.0, linestyles=(0,(3,2)), zorder=5)
    A = load('arch_sens')
    for g,p in A:
        t = str(p.get('TYPE','')); gg = g.intersection(RANCH)
        if gg.is_empty: continue
        if 'Very' in t: fill(ax, gg, facecolor='none', edgecolor='#d50000', hatch='\\\\\\\\', lw=0, zorder=4)
        elif 'Sens' in t: fill(ax, gg, facecolor='none', edgecolor='#ef6c00', hatch='..', lw=0, zorder=4)
    for g,p in load('cultural'):
        if RANCH.contains(g): ax.plot(g.x, g.y, marker='*', ms=7, color='#ffd600', mec='black', zorder=11)
    rl = [g for g,p in load('ridgelines')]; lines(ax, rl, colors='#6a1b9a', linewidths=1.4, zorder=6)
    st = unary_union([g for g,p in load('streams_clip')]); fill(ax, st, facecolor='#4fc3f7', edgecolor='none', alpha=0.9, zorder=3)
    roads_layer(ax, private=False, col='#222', lab=True)
    parcels_outline(ax, color='#333', lw=0.5, label_color='#111'); ranch_outline(ax, color='#b8860b', lw=1.4)
    h = [Patch(facecolor='#2e7d32', alpha=0.7, label='Oak woodland (WHR 2008)'), Patch(facecolor='#00897b', alpha=0.7, label='Riparian'), Patch(facecolor='#c5b358', alpha=0.7, label='Chaparral / scrub'),
         Patch(facecolor='#f5e6a3', alpha=0.7, label='Grassland'), Patch(facecolor='#e0c9a6', alpha=0.7, label='Cropland / orchard'), Patch(facecolor='#4fc3f7', label='Stream'),
         Patch(facecolor='none', edgecolor='#1565c0', hatch='////', label='Southern California steelhead critical habitat'),
         Line2D([],[],color='#6a1b9a',lw=1.0,ls='--',label='CNDDB rare-species occurrence (generalised)'),
         Patch(facecolor='none', edgecolor='#d50000', hatch='\\\\\\\\', label='Archaeological sensitivity: very sensitive'),
         Patch(facecolor='none', edgecolor='#ef6c00', hatch='..', label='Archaeological sensitivity: sensitive'),
         Line2D([],[],color='#6a1b9a',lw=1.4,label='Prominent ridgeline (county)')]
    legend(ax, h, loc='lower right', title='Habitat & culture', fs=4.6); scalebar(ax, color='black'); north(ax, color='black')
    save(f, 'm6_habitat.png')

def m7():
    f, ax = fig(); base(ax, 'naip', dim=0.35)
    prog = json.load(open(B+'program.json'))
    for g in prog:
        for apn in g['parcels']:
            fill(ax, PARCELS[apn], facecolor=g['color'], edgecolor='white', lw=0.5, alpha=0.62, zorder=3)
    for g in prog:
        for apn in g['parcels']:
            c = PARCELS[apn].representative_point()
            ax.text(c.x, c.y+40, g['id'], ha='center', va='bottom', fontsize=6.2, fontweight='bold', color='white', zorder=9, path_effects=[pe.withStroke(linewidth=1.6, foreground='black')])
            ax.text(c.x, c.y-30, apn_label(apn), ha='center', va='top', fontsize=3.8, color='white', zorder=9, path_effects=[pe.withStroke(linewidth=1.2, foreground='black')])
    roads_layer(ax, private=True, lab=True)
    ranch_outline(ax)
    h = [Patch(facecolor=g['color'], alpha=0.85, label=f"{g['id']}  {g['role']}  · lots {g['lots']}  · {g['acres']:,} ac") for g in prog]
    legend(ax, h, loc='lower right', title='Proposed program (for discussion — subject to entitlement)', fs=4.3, ncol=1); scalebar(ax); north(ax)
    save(f, 'm7_program.png')

if __name__ == '__main__':
    for name in sys.argv[1:]:
        print('render', name, flush=True); globals()[name]()
        print('done', name, flush=True)
