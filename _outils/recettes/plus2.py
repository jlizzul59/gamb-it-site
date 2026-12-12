#!/usr/bin/env python3
"""Assemble les recettes des fichiers p2_*.txt (plats) et p2d_*.txt (desserts) dans menus/recettes-plus2.js.

Usage (depuis la racine du site) :
  python3 -m http.server 8765 &   puis   python3 _outils/recettes/dump.py /tmp/full.json
  python3 _outils/recettes/plus2.py /tmp/full.json

Plats, une ligne : id|Nom|for|p|t|pays|ingrédients|étapes|batch|jour J|drapeaux
  for : f (famille), l (midi), lf (les deux) · ingrédients : "poulet 140, oignon 60" (par portion)
  étapes séparées par " >> " · batch : "c:texte ; o:texte" (c cru, o four, f feu, g congélation) ou vide
  drapeaux : s (tout simple), g (gourmand), p (protéiné)
Desserts, une ligne : id|Nom|type|t|ingrédients|étapes|drapeaux|repos
  type : fruit, creme, gateau, biscuit, glace · drapeaux : n (sans cuisson), p (protéiné) · repos : « 2 h » ou vide

Le fichier produit ajoute ses recettes à MENUS_EXTRA (plats) et MENUS_DESSERTS (desserts) au chargement,
et fournit MENUS_PROT : grammes de protéines par unité d'ingrédient (pour le filtre « Protéiné »).
"""
import glob, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
FULL = json.load(open(sys.argv[1] if len(sys.argv) > 1 else '/tmp/full.json'))
PAYS = json.load(open(os.path.join(HERE, 'pays.json')))
PAYS.update({"Irlande": "Europe", "Pays-Bas": "Europe", "Autriche": "Europe", "Croatie": "Europe", "Islande": "Europe", "Norvège": "Europe",
             "Sicile": "Europe", "Corse": "France", "Taïwan": "Asie", "Singapour": "Asie", "Sri Lanka": "Asie", "Cambodge": "Asie",
             "Birmanie": "Asie", "Pakistan": "Asie", "Syrie": "Moyen-Orient", "Arménie": "Moyen-Orient", "Chypre": "Europe",
             "Canada": "Amériques", "Texas": "Amériques", "Guatemala": "Amériques", "Costa Rica": "Amériques", "Hong Kong": "Asie",
             "Martinique": "Amériques", "Guadeloupe": "Amériques", "Madagascar": "Afrique", "Maurice": "Afrique", "Mali": "Afrique", "Cap-Vert": "Afrique", "Salvador": "Amériques"})

NEWI = {
    "skyr": {"n": "Skyr nature", "r": "cr", "u": "g", "k": 0.62},
    "yaourtgrec": {"n": "Yaourt à la grecque", "r": "cr", "u": "g", "k": 1.0},
    "cottage": {"n": "Cottage cheese", "r": "cr", "u": "g", "k": 0.98, "c": "Fromages & crème"},
    "proteine": {"n": "Protéine en poudre (whey) vanille ou neutre", "r": "co", "u": "g", "k": 3.8},
    "tempeh": {"n": "Tempeh", "r": "cr", "u": "g", "k": 1.9, "c": "Œufs & légumineuses"},
    "tofusoyeux": {"n": "Tofu soyeux", "r": "cr", "u": "g", "k": 0.55, "c": "Œufs & légumineuses"},
    "tofufume": {"n": "Tofu fumé", "r": "cr", "u": "g", "k": 1.6, "c": "Œufs & légumineuses"},
    "blancsoeuf": {"n": "Blancs d'œufs (frais ou en brique)", "r": "cr", "u": "pc", "k": 17, "c": "Œufs & légumineuses"},
    "graineschia": {"n": "Graines de chia", "r": "co", "u": "g", "k": 4.9, "c": "Fruits secs"},
    "blancdinde": {"n": "Blanc de dinde en tranches", "r": "bo", "u": "g", "k": 1.0, "c": "Viandes"},
    "bresaola": {"n": "Bresaola (viande des Grisons)", "r": "bo", "u": "g", "k": 1.5, "c": "Viandes"},
    "surimi": {"n": "Surimi", "r": "cr", "u": "g", "k": 1.0, "c": "Poissons & crevettes"},
    "lentillescuites": {"n": "Lentilles vertes cuites (bocal)", "r": "co", "u": "g", "k": 1.1, "c": "Œufs & légumineuses"},
    "steakhache": {"n": "Steak haché 5 % (surgelé ou frais)", "r": "bo", "u": "pc", "k": 125, "c": "Viandes"},
    "pouletcuit": {"n": "Poulet rôti effiloché (ou blanc cuit)", "r": "bo", "u": "g", "k": 1.6, "c": "Viandes"},
    "galetteriz": {"n": "Galettes de riz soufflé", "r": "co", "u": "pc", "k": 28},
    "paincomplet": {"n": "Pain complet", "r": "pa", "u": "g", "k": 2.5, "s": 1, "c": "Féculents"},
    "wrapcomplet": {"n": "Wraps complets", "r": "co", "u": "pc", "k": 150, "s": 1, "c": "Féculents"},
    "patesprot": {"n": "Pâtes de lentilles ou de pois chiches", "r": "co", "u": "g", "k": 3.4, "s": 1, "c": "Féculents"},
    "sarrasin": {"n": "Sarrasin (kasha)", "r": "co", "u": "g", "k": 3.4, "s": 1, "c": "Féculents"},
    "laitamande": {"n": "Lait d'amande", "r": "cr", "u": "ml", "k": 0.15},
}

# Grammes de protéines par unité (g, ml ou pièce selon l'ingrédient). Valeurs moyennes, à ± 10 %.
PROT = {
    "poulet": .23, "dinde": .24, "boeuf": .21, "porc": .22, "jambon": .19, "saumon": .2, "saumoncru": .2, "saumonfume": .22, "cabillaud": .18,
    "colin": .17, "lieu": .18, "merlu": .17, "crevettes": .2, "crevcrues": .18, "thon": .26, "toncru": .24, "sardines": .24, "maquereau": .19,
    "calamars": .16, "stjacques": .17, "haddock": .2, "daurade": .2, "truite": .2, "moules": .12, "agneau": .2, "veau": .21, "rumsteck": .22,
    "paleron": .2, "roti": .22, "echine": .18, "cotesporc": .2, "canard": .2, "confit": .2, "cuisse": .18, "hautcuisse": .19, "ailes": .18,
    "lapin": .21, "porchache": .14, "saucisse": .13, "toulouse": .15, "merguez": .15, "chorizo": .24, "lardons": .15, "bacon": .15,
    "pancetta": .15, "jambonsec": .28, "boudin": .1, "foievolaille": .2, "fumee": .13, "anchois": .25,
    "tofu": .13, "tofufume": .16, "tofusoyeux": .05, "tempeh": .19, "edamame": .11, "lentilles": .24, "lentillesvertes": .24, "lentillescuites": .09,
    "poischiches": .07, "haricotsrouges": .08, "haricotsblancs": .07, "haricotsnoirs": .08, "flageolets": .07, "poiscasses": .23, "feves": .07,
    "quinoa": .14, "boulgour": .12, "sarrasin": .13, "pates": .12, "spaghetti": .12, "penne": .12, "macaroni": .12, "orzo": .12, "tagl": .12,
    "conchiglioni": .12, "vermicelles": .12, "patesprot": .22, "nouilles": .11, "nouillesriz": .06, "ramenn": .1, "udonn": .03, "riz": .07,
    "rizjasmin": .07, "rizrond": .07, "rizsushi": .07, "semoule": .12, "semoulefine": .12, "polenta": .08, "gnocchis": .03, "lasagne": .12,
    "farine": .1, "farinesarrasin": .12, "flocons": .13, "pdt": .02, "patatedouce": .016, "painscampagne": .09, "baguette": .09,
    "paincomplet": .1, "pita": 6, "naan": 8, "tortillas": 5, "wrapcomplet": 6, "tortillasmais": 1.5, "painburger": 8, "painmie": 2.5,
    "galette": 3, "crepes": 3, "brioche": 2.5, "galetteriz": .7, "patepizza": .08,
    "oeuf": 6.5, "blancsoeuf": 3.6, "lait": .033, "laitamande": .005, "yaourt": .04, "fromageblanc": .075, "skyr": .1, "yaourtgrec": .06,
    "cottage": .11, "proteine": .78, "ricotta": .1, "mozza": .18, "feta": .17, "emmental": .28, "comte": .27, "parmesan": .33,
    "pecorino": .3, "chevre": .2, "halloumi": .21, "cheddarbloc": .25, "cheddar": 4, "raclette": .23, "reblochon": .2, "maroilles": .2,
    "bleu": .2, "mascarpone": .05, "fromagefrais": .06, "creme": .025, "cremeepaisse": .025, "cremeliquide": .02, "houmous": .07,
    "beurrecacahuete": 4, "amandes": .21, "poudreamande": .21, "cajou": .18, "cacahuete": .25, "noix": .15, "noisettes": .15,
    "pignons": .14, "sesame": 1, "graineschia": .17, "tahin": 2.5, "petitspois": .05, "brocoli": .03, "epinards": .03, "champignons": .03,
    "mais": .03, "petitspoiscarottes": .04, "choubxl": .03, "asperges": .02, "cordonbleu": 18, "poissonpane": 12, "ravioli": .1,
    "pateravioli": 1, "surimi": .08, "blancdinde": .2, "bresaola": .32, "steakhache": 21, "pouletcuit": .27, "chocolat": .07, "cacao": .2,
}

I = dict(FULL["I"]); ALLI = dict(I); ALLI.update(NEWI)
PROTS = {r["p"] for r in FULL["R"] if r.get("p")}
mine = lambda i: i.startswith("y") or i.startswith("dy_")
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("œ", "oe"))
old_ids = {r["id"] for r in FULL["R"] if not mine(r["id"])}
old_names = {norm(r["n"]) for r in FULL["R"] if not mine(r["id"])}
PO = {"c": "cru", "o": "four", "f": "feu", "g": "gel"}
errs, out, bc, des, seen_ids, seen_names = [], [], {}, [], set(), set()

def ings_of(ing, where):
    res = []
    for it in [x.strip() for x in ing.split(',') if x.strip()]:
        m = re.match(r"^([a-z0-9]+)\s+([0-9.]+)$", it)
        if not m: errs.append(f"{where} : ingrédient mal écrit « {it} »"); continue
        if m.group(1) not in ALLI: errs.append(f"{where} : ingrédient inconnu {m.group(1)}"); continue
        q = float(m.group(2)); res.append([m.group(1), int(q) if q == int(q) else q])
    return res

def check_id_name(rid, n, where):
    if rid in old_ids or rid in seen_ids: errs.append(f"{where} : id en double {rid}")
    nn = norm(n)
    if nn in old_names or nn in seen_names: errs.append(f"{where} : nom déjà pris « {n} »")
    seen_ids.add(rid); seen_names.add(nn)

for f in sorted(glob.glob(os.path.join(HERE, 'p2_*.txt'))):
    for ln, line in enumerate(open(f, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line.startswith('#'): continue
        parts = line.split('|'); where = f"{os.path.basename(f)}:{ln}"
        if len(parts) != 11: errs.append(f"{where} : {len(parts)} champs"); continue
        rid, n, fr, p, t, pays, ing, st, b, j, fl = [x.strip() for x in parts]
        rid = "y" + rid; check_id_name(rid, n, where)
        if p not in PROTS: errs.append(f"{where} : protéine inconnue {p}")
        if pays not in PAYS: errs.append(f"{where} : pays sans région {pays}")
        steps = [s.strip() for s in st.split('>>') if s.strip()]
        if len(steps) < 2: errs.append(f"{where} : moins de 2 étapes")
        forv = {"f": ["fam"], "l": ["l2"], "lf": ["l2", "fam"]}.get(fr)
        if not forv: errs.append(f"{where} : for inconnu {fr}")
        r = {"id": rid, "n": n, "for": forv, "p": p, "t": int(t), "ing": ings_of(ing, where), "st": steps, "pays": pays, "reg": PAYS.get(pays, "France")}
        if 's' in fl: r["simple"] = 1
        if 'g' in fl: r["tag"] = "plaisir"
        if 'p' in fl: r["prot"] = 1
        out.append(r)
        tasks = []
        for x in [y.strip() for y in b.split(';') if y.strip()]:
            if len(x) > 2 and x[1] == ':' and x[0] in PO: tasks.append([PO[x[0]], x[2:].strip()])
            else: errs.append(f"{where} : tâche batch mal écrite « {x} »")
        bc[rid] = {"t": tasks, "j": j or "Réchauffer doucement avant de servir."}

DT = {"fruit", "creme", "gateau", "biscuit", "glace"}
for f in sorted(glob.glob(os.path.join(HERE, 'p2d_*.txt'))):
    for ln, line in enumerate(open(f, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line.startswith('#'): continue
        parts = line.split('|'); where = f"{os.path.basename(f)}:{ln}"
        if len(parts) != 8: errs.append(f"{where} : {len(parts)} champs"); continue
        rid, n, dt, t, ing, st, fl, w = [x.strip() for x in parts]
        rid = "dy_" + rid; check_id_name(rid, n, where)
        if dt not in DT: errs.append(f"{where} : type inconnu {dt}")
        steps = [s.strip() for s in st.split('>>') if s.strip()]
        if len(steps) < 2: errs.append(f"{where} : moins de 2 étapes")
        d = {"id": rid, "n": n, "dt": dt, "t": int(t), "ing": ings_of(ing, where), "st": steps, "dessert": 1}
        if 'n' in fl: d["nc"] = 1
        if 'p' in fl: d["prot"] = 1
        if w: d["w"] = w
        des.append(d)

if errs:
    print("\n".join(errs[:120])); print(len(errs), "erreurs"); sys.exit(1)

kc = lambda r: sum(q * ALLI[i]["k"] for i, q in r["ing"])
pr = lambda r: sum(q * PROT.get(i, 0) for i, q in r["ing"])
js = ("// Think'n'Cook : encore plus de recettes, dont des plats et desserts protéinés (skyr, cottage, tofu…).\n"
      "// Généré par _outils/recettes/plus2.py à partir des fichiers p2_*.txt et p2d_*.txt, ne pas éditer à la main.\n"
      "window.MENUS_PROT=" + json.dumps(PROT, separators=(",", ":")) + ";\n"
      "(()=>{const X=" + json.dumps({"I": NEWI, "R": out, "BC": bc, "D": des}, ensure_ascii=False, separators=(",", ":")) + ";\n"
      "const E=window.MENUS_EXTRA=window.MENUS_EXTRA||{I:{},R:[],D:[],BC:{}};E.I=E.I||{};E.R=E.R||[];E.BC=E.BC||{};\n"
      "Object.assign(E.I,X.I);X.R.forEach(r=>E.R.push(r));Object.assign(E.BC,X.BC);\n"
      "const S=window.MENUS_DESSERTS;if(S){Object.assign(S.I,X.I);X.D.forEach(d=>S.R.push(d))}})();\n")
open(os.path.join(HERE, '..', '..', 'menus', 'recettes-plus2.js'), 'w', encoding='utf-8').write(js)
print(len(out), "plats +", len(des), "desserts ;", len(js) // 1024, "Ko")
print("par protéine :", dict(Counter(r["p"] for r in out).most_common()))
print("par région :", dict(Counter(r["reg"] for r in out).most_common()))
print("simples :", sum(1 for r in out if r.get("simple")), "· midi :", sum(1 for r in out if "l2" in r["for"]),
      "· gourmands :", sum(1 for r in out if r.get("tag")))
hp = [r for r in out if pr(r) >= 30]
print("≥ 30 g de protéines :", len(hp), "plats ; desserts ≥ 15 g :", sum(1 for d in des if pr(d) >= 15))
print("kcal : min", round(min(map(kc, out))), "max", round(max(map(kc, out))), "· skyr dans", sum(1 for r in out + des if any(i == "skyr" for i, _ in r["ing"])), "recettes")
for r in out:
    if kc(r) < 250 or kc(r) > 1100: print("  kcal à vérifier :", r["id"], round(kc(r)))
