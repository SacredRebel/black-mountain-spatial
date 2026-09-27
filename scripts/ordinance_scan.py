"""Extract the OS-zone column of the county permitted-use matrix (Sec. 8105-4) from the Non-Coastal Zoning Ordinance PDF.

    python scripts/ordinance_scan.py /tmp/bmr/vcnczo.pdf > /tmp/bmr/usematrix.json

Uses pypdf layout-mode text: finds the column header row (OS-REC OS AE RA ...) on each page, then assigns every
permit symbol (E, ZC, ZCW, PD, CUP) on a line to the nearest column by character position. Rows whose label sits on a
previous line carry the last two non-symbol lines as context. Read the result, do not trust it blindly.
"""
import re, sys, json
from pypdf import PdfReader
SYM = {'E', 'ZC', 'ZCW', 'PD', 'CUP'}
def scan(pdf, pages=range(89, 109)):
    r = PdfReader(pdf); rows = []
    for pi in pages:
        lines = r.pages[pi].extract_text(extraction_mode='layout').split('\n'); cols = None
        for ln in lines:
            if re.search(r'\bREC\s+OS\s+AE\s+RA\b', ln):
                cols = {m.group(0): m.start() + len(m.group(0)) / 2 for m in re.finditer(r'\S+', ln)}; break
        if not cols: continue
        names = list(cols); centers = list(cols.values()); prev = []
        for ln in lines:
            toks = [(m.group(0), m.start() + len(m.group(0)) / 2) for m in re.finditer(r'\S+', ln)]
            syms = [(s, x) for s, x in toks if s in SYM]; s = ln.strip()
            if not syms:
                if s and not s.startswith(('*', 'Italicized', 'E =', 'ZC =', 'unless', 'exempted', 'Division', 'PD =', 'CUP =', 'LAND USE', 'PERMIT', 'REC', 'Sec. 8105', 'Residential and')): prev = (prev + [s])[-2:]
                continue
            text = ln[:int(min(x for _, x in syms)) - 2].strip(); a = {}
            for s_, x in syms:
                j = min(range(len(centers)), key=lambda k: abs(centers[k] - x)); a[names[j]] = s_
            rows.append({'page': pi, 'text': text, 'context': ' / '.join(prev), 'OS': a.get('OS', ''), 'OS-REC': a.get('OS-REC', ''), 'AE': a.get('AE', ''), 'RA': a.get('RA', ''), 'TRU': a.get('TRU', '')}); prev = []
    return rows
if __name__ == '__main__':
    print(json.dumps(scan(sys.argv[1]), indent=1))
