#!/usr/bin/env python3
"""Erzeugt bls.js (alle Lebensmittel des Bundeslebensmittelschlüssels 4.0) für die Offline-Suche der App.

Quelle: Max Rubner-Institut (2025): Bundeslebensmittelschlüssel (BLS), Version 4.0 – Deutsche Nährstoffdatenbank.
Karlsruhe. DOI 10.25826/Data20251217-134202-0, Lizenz CC BY 4.0.
Änderungen: nur Auswahl der Spalten (Energie, Makros, 24 Nährstoffe nach NUTK), Rundung auf 3 gültige Stellen,
„<LOD“/„<LOQ“/„TR“ als 0, „-“ als unbekannt, Salz aus Natrium × 2,5 wenn NACL fehlt, Vitamin B6 µg → mg,
Omega-3 = EPA + DHA (wie in der App), Getränke je 100 ml statt 100 g (Dichte ≈ 1 angenommen), Gruppe der App zugeordnet.

Aufruf: python3 app/bls/bls-build.py <Pfad>/BLS_4_0_Daten_2025_DE.xlsx  (schreibt bls.js im Hauptordner)
Braucht pandas + openpyxl.
"""
import json, math, os, re, sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = sys.argv[1]
d = pd.read_excel(src)

cols = {}
for c in d.columns:
    m = re.match(r'^(\S+) (?!Datenherkunft|Referenz)(.*)\[', c)
    if m: cols[m.group(1)] = c
cols['NA'] = [c for c in d.columns if c.startswith('NA ')][0]

def g(r, k, f=1.0):
    v = r[cols[k]]
    if v is None or (isinstance(v, float) and math.isnan(v)): return None
    if isinstance(v, str):
        return 0.0 if v.strip() in ('<LOD', '<LOQ', '<LOD or <LOQ', 'TR') else None
    return float(v) * f

def vec(r):
    salt = g(r, 'NACL')
    if salt is None and g(r, 'NA') is not None: salt = g(r, 'NA') * 2.5 / 1000
    epa, dha = g(r, 'F20:5CN3', 1000), g(r, 'F22:6CN3', 1000)
    o3 = None if epa is None and dha is None else (epa or 0) + (dha or 0)
    return [g(r, 'FIBT'), g(r, 'SUGAR'), g(r, 'FASAT'), salt, g(r, 'VITA'), g(r, 'VITD'), g(r, 'VITE'), g(r, 'VITK'),
            g(r, 'THIA'), g(r, 'RIBF'), g(r, 'NIAEQ'), g(r, 'VITB6', 0.001), g(r, 'FOL'), g(r, 'VITB12'), g(r, 'VITC'),
            g(r, 'K'), g(r, 'CA'), g(r, 'MG'), g(r, 'FE'), g(r, 'ZN'), g(r, 'ID'), o3, epa, dha]

def rnd(x):
    if x is None: return None
    if x == 0: return 0
    v = float('%.3g' % x)
    return int(v) if v == int(v) and abs(v) < 1e15 else v

# Gruppen der App (FCATS-Index): 0 Milch & Eier, 1 Fleisch & Fisch, 2 Kohlenhydrate, 3 Obst & Gemüse, 4 Fette & Nüsse, 6 Fertiges & Süßes, 7 Getränke
NUT = re.compile(r'nuss|nüss|mandel|pistazie|kern|samen|sesam|leinsamen|chia|erdnuss|marone|kastanie|nussmus|mus\b', re.I)
def cat(code, name):
    L = code[0]
    if L == 'K' and re.search(r'pilz|champignon|pfifferling|morchel|shiitake|seitling|trüffel|egerling', name, re.I): return 3
    if L in 'BCK': return 2
    if L == 'E': return 0 if re.match(r'(Hühnerei|Ei |Eigelb|Eiklar|Eiweiß|Enten|Gänse|Wachtel|Vollei|Trockenvollei|Rührei|Spiegelei)', name) else 2
    if L in 'FG': return 3
    if re.match(r'^\S*drink\b', name, re.I): return 7
    if L == 'H': return 4 if NUT.search(name) else 3
    if L == 'M': return 0
    if L in 'NP': return 7
    if L == 'Q': return 4
    if L in 'TUVW': return 1
    return 6  # D, R, S, X, Y
DRINK = re.compile(r'^(Vollmilch|Milch|Rohmilch|Vorzugsmilch|H-Milch|ESL-Milch|Magermilch|Trinkmilch|Buttermilch|Kefir|Trinkjoghurt|Milchmischgetränk|Molke|Kakaogetränk|Kakao \(Getränk|Ayran|Lassi)|drink\b|Drink\b|getränk', re.I)
def per(code, name):
    if code[0] in 'NP' or re.match(r'^\S*drink\b', name, re.I): return 1
    if code[0] == 'M' and DRINK.search(name) and not re.search(r'pulver', name, re.I): return 1
    return 0

# Schon in der Bibliothek (gleiche Werte je 100 g/ml) → nicht doppelt anbieten.
zu = json.load(open(os.path.join(ROOT, 'app/bls/zuordnung-bls.json')))
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
perst = set(re.findall(r'\["(f_[a-z0-9_]+)", "[^"]*", "st"', html))
have = {v for k, v in zu.items() if v and k not in perst}

rows, skip = [], 0
for _, r in d.iterrows():
    code, name = r['BLS Code'], str(r['Lebensmittelbezeichnung']).strip()
    if code in have: skip += 1; continue
    kcal, p, f, c = g(r, 'ENERCC'), g(r, 'PROT625'), g(r, 'FAT'), g(r, 'CHO')
    v = [rnd(x) for x in vec(r)]
    while v and v[-1] is None: v.pop()
    rows.append([code, name, cat(code, name), per(code, name), rnd(p or 0), rnd(kcal or 0), rnd(f), rnd(c)] + v)

head = ('/* Bundeslebensmittelschlüssel (BLS) 4.0 – Max Rubner-Institut (2025), Karlsruhe, DOI 10.25826/Data20251217-134202-0, '
        'Lizenz CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Geändert: Spaltenauswahl, Rundung, Getränke je 100 ml, '
        'siehe app/bls/bls-build.py. Zeile = [Code, Name, Gruppe, 0 g/1 ml, Eiweiß, kcal, Fett, KH, Nährstoffe nach NUTK …]. */\n')
out = os.path.join(ROOT, 'bls.js')
with open(out, 'w', encoding='utf-8') as fh:
    fh.write(head + 'window.BLSDATA=' + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + ';\n')
    # Buchstabe der BLS-Hauptgruppe je Bibliothekseintrag (für die Untergruppen der Lebensmittelliste)
    fh.write('window.BLSLIBL=' + json.dumps({k: v[0] for k, v in sorted(zu.items()) if v}, separators=(',', ':')) + ';\n')
print(len(rows), 'Lebensmittel,', skip, 'schon in der Bibliothek,', os.path.getsize(out), 'Bytes')
