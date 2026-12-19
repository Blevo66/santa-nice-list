"""Build names.json from the "2026 Christmas Schedule" spreadsheet export (.xlsx).

Usage: python3 tools/extract_names.py <schedule.xlsx> names.json

Reads the tab whose name contains "grotto". Every "Child's name" header starts a list of
names for one date (the date label sits a row or two above it, in the same column).
The topmost block of headers is the grotto days; any block further down the tab
(e.g. "Mon 7th Dec" at row ~101) is Mini Monday. A column's list stops at the next date
label or header in that column. Only first names are published (surnames dropped): never ages or gifts.
Entries containing "?" are skipped as unconfirmed.
"""
import json, re, sys, datetime
import openpyxl

MONTHS = dict(jan=1, feb=2, mar=3, apr=4, may=5, jun=6, jul=7, aug=8, sep=9, oct=10, nov=11, dec=12)
DATE_RE = re.compile(r'(\d{1,2})\s*(?:st|nd|rd|th)?\.?\s+([A-Za-z]{3})')
YEAR = 2026

def text(v):
    return '' if v is None else re.sub(r'\s+', ' ', str(v)).strip()

def is_header(v):   # exactly "Child's name" (any apostrophe, any case), never free text that mentions a child
    return bool(re.fullmatch(r"child['’]?s?\s*names?", text(v), re.I))
def first_name(n):
    """Public screen: first name only, with normal capitals. "THEO CLARK-EBBINS" -> "Theo", "Enzo-Devon" stays."""
    n = re.sub(r'\s*-\s*', '-', n).split(' ')[0]   # "Hollie -Rose" -> "Hollie-Rose"
    if (n.isupper() and len(n) > 3) or n.islower():   # keep initials like "JJ"
        n = '-'.join(p[:1].upper() + p[1:].lower() for p in n.split('-'))
    return n

def is_label(v):
    m = DATE_RE.search(text(v)); return bool(m and m.group(2).lower() in MONTHS)

def iso(label):
    m = DATE_RE.search(label)
    if not m or m.group(2).lower() not in MONTHS: return None
    return datetime.date(YEAR, MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()

def main(src, out):
    wb = openpyxl.load_workbook(src, data_only=True)
    ws = next(wb[n] for n in wb.sheetnames if 'grotto' in n.lower())
    rows = [[c for c in r] for r in ws.iter_rows(values_only=True)]
    headers = [(r, c) for r, row in enumerate(rows) for c, v in enumerate(row) if is_header(v)]
    if not headers: raise SystemExit("No \"Child's name\" headers found")
    first_row = min(r for r, _ in headers)
    days, mini = [], []
    for r, c in sorted(headers, key=lambda h: (h[0], h[1])):
        label = ''
        for up in range(r - 1, max(-1, r - 5), -1):
            if is_label(rows[up][c] if c < len(rows[up]) else None): label = text(rows[up][c]); break
        names = []
        for down in range(r + 1, len(rows)):
            v = rows[down][c] if c < len(rows[down]) else None
            if is_label(v) or is_header(v): break
            n = text(v)
            if n and '?' not in n and not re.fullmatch(r'[\d.]+', n): names.append(first_name(n))
        entry = {"label": label, "date": iso(label), "names": names}
        (days if r == first_row else mini).append(entry)
    data = {"updated": datetime.datetime.now().isoformat(timespec='minutes'), "days": days, "mini": mini}
    with open(out, 'w') as f: json.dump(data, f, ensure_ascii=False)
    print(f"grotto: {len(days)} days, {sum(len(d['names']) for d in days)} names | "
          f"mini monday: {len(mini)} days, {sum(len(d['names']) for d in mini)} names")

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
