from pathlib import Path
s=Path('plan_l63.py').read_text()
i=s.index('        for o in cuts:',s.index('def build3d'))
j=s.index('            if o["kind"] in ("window"',i)
s=s[:i]+'''        # Sweep one horizontal band at a time to preserve stacked openings.
        heights=sorted({0.,z1-z0}|{op[k] for op in cuts for k in ('sill','head')})
        for low,high in zip(heights,heights[1:]):
            if high-low<1e-4:continue
            s=0.
            for op in cuts:
                if op['sill']>=high or op['head']<=low:continue
                a,b=op['s0'],op['s1']
                if a>s+.0001:M.wallseg(p+d*s,p+d*a,w['t'],z0+low,z0+high,mo,mi,u0=s)
                s=max(b,s)
            if s<L-.0001:M.wallseg(p+d*s,q,w['t'],z0+low,z0+high,mo,mi,u0=s)
        for o in cuts:
            a,b=o['s0'],o['s1']
            P0,P1=p+d*a,p+d*b
'''+s[j:]
s=s[:s.index('            s = b\n        if s < L',i)]+s[s.index('        # infill',i):]
Path('plan_fixed.py').write_text(s)
