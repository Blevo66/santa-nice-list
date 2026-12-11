"""Build checkin/bookings.enc.json for the grotto check-in app from the two booking exports.

Usage:
  CHECKIN_CODE='the room code' python3 tools/build_checkin_bookings.py <DigiTickets Event_Bookings.xlsx> <Vennersys Bookings_By_Day_Detail.xlsx>

The file is public on GitHub, so it is encrypted (AES-256-GCM, key from the room code via PBKDF2-SHA256).
The iPads unlock it with the room code typed in at setup. Exports (with addresses, phones, emails) are never committed:
only booker first name + surname, children's names, ages, wishes, date, slot, source and booking number go in.
Child IDs are derived from the booking, so re-building from newer exports keeps them stable.
"""
import sys, os, re, json, base64, hashlib, datetime
import openpyxl
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
MONTHS={m:i for i,m in enumerate(['january','february','march','april','may','june','july','august','september','october','november','december'],1)}
TITLES={'mr','mrs','miss','ms','mx','dr','master','rev','sir','lady','prof'}
def tc(s):  # tidy capitalisation only when the whole thing is lower/upper case
    s=re.sub(r'\s+',' ',str(s or '')).strip()
    return ' '.join(w[:1].upper()+w[1:].lower() if (w.islower() or w.isupper()) and len(w)>1 else (w.upper() if len(w)==1 else w) for w in s.split(' ')) if s else ''
def split_name(full):
    w=[x for x in re.sub(r'\s+',' ',str(full or '')).strip().split(' ') if x]
    while w and w[0].lower().strip('.') in TITLES: w=w[1:]
    if not w: return '',''
    if len(w)==1: return '',tc(w[0])
    return tc(w[0]), tc(' '.join(w[1:]) if w[-2].lower() in ('de','van','von','le','la','du','da','st','st.','mc','mac') else w[-1])
def clean(s): return re.sub(r'\s+',' ',str(s if s is not None else '')).strip()

SALT=b'lwp-grotto-checkin-v1'; ITER=250000

def parse(DIGI, VENN):
    rows=[]; issues=[]

    dg_bookings=dg_kids=vs_bookings=vs_kids=0
    if DIGI:
        # ---- DigiTickets ("Event_Bookings") ----
        ws=openpyxl.load_workbook(DIGI,data_only=True).active
        hdr=[c.value for c in ws[1]]; ix={h:i for i,h in enumerate(hdr) if h}
        dg_bookings=dg_kids=0
        for r in ws.iter_rows(min_row=2,values_only=True):
            if not any(r): continue
            sess=clean(r[ix['Session']]); ref=clean(r[ix['Booking Ref']])
            m=re.search(r'(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+(\d{4})\s*\((\d{1,2}:\d{2})',sess)
            if not m: issues.append(f'DigiTickets {ref}: could not read the date in "{sess}"'); continue
            date=f'{m.group(3)}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}'; slot=m.group(4).zfill(5)
            first,sur=split_name(r[ix['Name']])
            sp=lambda v: [clean(x) for x in str(v).split('---')] if v is not None else []
            names,ages,wishes=sp(r[ix['Name (Grotto)']]),sp(r[ix['Age (Grotto)']]),sp(r[ix['Present (Grotto)']])
            qty=r[ix['Qty']]
            dg_bookings+=1
            if not sur: issues.append(f'DigiTickets {ref} ({date} {slot}): no booker name in the export, so it can only be found by typing it in')
            if qty and len(names)!=qty: issues.append(f'DigiTickets {ref}: {qty} tickets but {len(names)} children named')
            for i,n in enumerate(names):
                if not n: continue
                a=ages[i] if i<len(ages) else ''; w=wishes[i] if i<len(wishes) else ''
                if a.lower() in ('n/a','na','-'): a=''
                rows.append([date,slot,first,sur,tc(n) if n.islower() else n,a,w or 'NA','DigiTickets',ref,'']); dg_kids+=1

    if VENN:
        # ---- Vennersys ("Bookings By Day Detail") ----
        ws=openpyxl.load_workbook(VENN,data_only=True).active
        g=lambda row,col: ws[f'{col}{row}'].value
        vs_bookings=vs_kids=0; cur=None; R=ws.max_row
        QN={"name":"What is your child's name","age":"What is your child's age","sex":"Is your child a girl or a boy","wish":"What's the one thing"}
        for row in range(1,R+1):
            d,e=g(row,'D'),g(row,'E')
            if d and e and re.match(r'\d{1,2} \w{3} \d{4}',str(d)):
                dt=datetime.datetime.strptime(str(d).strip(),'%d %b %Y'); cur={'date':dt.strftime('%Y-%m-%d'),'slot':str(e).strip().zfill(5)}; continue
            if cur is None: continue
            if str(g(row,'M') or '').startswith('LIN-CBK') and g(row,'E'):
                cur.update(ref=clean(g(row,'M')),payee=clean(g(row,'E')),parts=g(row,'V'),status=clean(g(row,'O')))
                continue
            if clean(g(row,'E'))=='Booking UDF Questions':
                q=str(g(row+1,'E') or '').split('\n'); a=str(g(row+1,'V') or '').split('\n')
                vs_bookings+=1
                if len(q)!=len(a): issues.append(f"Vennersys {cur.get('ref')}: questions and answers don't line up ({len(q)} vs {len(a)}), check this booking by hand")
                col={k:[] for k in QN}
                for qq,aa in zip(q,a):
                    for k,pre in QN.items():
                        if qq.strip().startswith(pre): col[k].append(clean(aa))
                first,sur=split_name(cur.get('payee'))
                names=col['name']
                if cur.get('parts') and len(names)!=cur['parts']: issues.append(f"Vennersys {cur['ref']}: {cur['parts']} participants but {len(names)} children named")
                if not names: issues.append(f"Vennersys {cur.get('ref')}: no children named")
                for i,n in enumerate(names):
                    if not n: continue
                    a_=col['age'][i] if i<len(col['age']) else ''; w=col['wish'][i] if i<len(col['wish']) else ''
                    rows.append([cur['date'],cur['slot'],first,sur,tc(n) if n.islower() else n,a_,w or 'NA','Vennersys',cur['ref'],'']); vs_kids+=1
                cur={'date':cur['date'],'slot':cur['slot']}

    return rows, issues, (dg_bookings, dg_kids, vs_bookings, vs_kids)

def build(rows):
    groups = {}
    for r in rows:
        date, slot, first, sur, child, age, wish, source, ref = r[:9]
        key = (source, ref or f'{first}|{sur}|{date}|{slot}')
        g = groups.setdefault(key, {"d": date, "s": slot, "f": first, "n": sur, "src": source, "ref": ref, "k": []})
        cid = hashlib.sha256(f"{source}|{ref}|{date}|{len(g['k'])}|{child}".encode()).hexdigest()[:10]
        g["k"].append([cid, child, age, wish or 'NA'])
    return sorted(groups.values(), key=lambda g: (g["d"], g["s"], g["n"].lower()))

def encrypt(obj, code):
    code = re.sub(r'[^A-Z0-9]', '', code.upper())   # same as the app: only letters and numbers count
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=SALT, iterations=ITER)
    key = kdf.derive(code.encode())
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode(), None)
    return {"v": 1, "iter": ITER, "iv": base64.b64encode(iv).decode(), "data": base64.b64encode(ct).decode()}

def decrypt(path, code):
    code = re.sub(r'[^A-Z0-9]', '', code.upper())
    f = json.load(open(path))
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=SALT, iterations=f.get('iter', ITER))
    key = kdf.derive(code.encode())
    return json.loads(AESGCM(key).decrypt(base64.b64decode(f['iv']), base64.b64decode(f['data']), None))

if __name__ == '__main__':
    # Usage:
    #   build from both exports:      CHECKIN_CODE=... build_checkin_bookings.py DIGI.xlsx VENN.xlsx
    #   refresh one system only:      CHECKIN_CODE=... build_checkin_bookings.py --digi DIGI.xlsx [--from YYYY-MM-DD]
    #                                  CHECKIN_CODE=... build_checkin_bookings.py --venn VENN.xlsx [--from YYYY-MM-DD]
    #   (keeps everything else in the current file; with --from, only that system's bookings on/after the date are replaced)
    code = os.environ.get('CHECKIN_CODE', '')
    if len(re.sub(r'[^A-Za-z0-9]', '', code)) < 6: raise SystemExit('Set CHECKIN_CODE to the room code (6+ letters and numbers).')
    args = sys.argv[1:]
    out = os.path.join(os.path.dirname(__file__), '..', 'checkin', 'bookings.enc.json')
    if args and args[0] in ('--digi', '--venn'):
        which = args[0]; path = args[1]; since = args[args.index('--from') + 1] if '--from' in args else ''
        src = 'DigiTickets' if which == '--digi' else 'Vennersys'
        rows, issues, counts = parse(path if which == '--digi' else None, path if which == '--venn' else None)
        rows = [r for r in rows if not since or r[0] >= since]
        fresh = build(rows)
        old = decrypt(out, code)['bookings']
        kept = [b for b in old if not (b['src'] == src and (not since or b['d'] >= since))]
        bookings = sorted(kept + fresh, key=lambda g: (g["d"], g["s"], g["n"].lower()))
        before = [b for b in old if b['src'] == src and (not since or b['d'] >= since)]
        print(f'{src}{" from " + since if since else ""}: {len(before)} bookings / {sum(len(b["k"]) for b in before)} children before -> {len(fresh)} / {sum(len(b["k"]) for b in fresh)} now')
    else:
        rows, issues, (db, dk, vb, vk) = parse(args[0], args[1])
        bookings = build(rows)
        print(f'DigiTickets: {db} bookings, {dk} children | Vennersys: {vb} bookings, {vk} children')
    payload = {"updated": datetime.datetime.now().isoformat(timespec='minutes'), "bookings": bookings}
    json.dump(encrypt(payload, code), open(out, 'w'))
    print(f'{len(bookings)} bookings, {sum(len(b["k"]) for b in bookings)} children written')
    for i in issues: print(' -', i)
