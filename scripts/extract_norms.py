"""Extrait les normes d'associations verbales des annexes A de deux articles.

Sources (PDF téléchargés depuis Persée, à placer dans sources/, non versionnés) :

  - Ferrand, L., & Alario, F.-X. (1998). Normes d'associations verbales pour
    366 noms d'objets concrets. L'Année psychologique, 98(4), 659-709.
    Fichier : psy_0003-5033_1998_num_98_4_28564.pdf   (89 participants)
  - Ferrand, L. (2001). Normes d'associations verbales pour 260 mots
    « abstraits ». L'Année psychologique, 101(4), 683-721.
    Fichier : psy_0003-5033_2001_num_101_4_29575.pdf  (100 participants)

L'annexe A de chaque article est un tableau à trois colonnes : mot test,
réponse(s), pourcentage de participants. Chaque ligne donne un pourcentage et
la ou les réponses qui l'ont obtenu (séparées par des virgules en cas
d'ex æquo).

Méthode. Les PDF de Persée contiennent une couche de texte (OCR). On lit la
position de chaque mot sur la page avec PyMuPDF, on range les mots dans les
trois colonnes d'après leur abscisse, on regroupe les mots en lignes d'après
leur ordonnée, puis on associe ligne à ligne les réponses et les pourcentages
de chaque mot test.

Le script ne corrige rien en silence : toute anomalie (nombre de lignes
différent entre réponses et pourcentages, pourcentage illisible, pourcentages
non décroissants…) est notée dans la colonne `anomalies` du fichier produit.

Usage :  py scripts/extract_norms.py
Sortie : normes/association_norms.csv
Dépendance : pymupdf (voir scripts/requirements.txt)
"""

import csv
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "normes" / "association_norms.csv"

# (identifiant, fichier, pages de l'annexe A [index PyMuPDF, à partir de 0],
#  nombre de participants)
SOURCES = [
    ("FA1998", "psy_0003-5033_1998_num_98_4_28564.pdf", range(16, 52), 89),
    ("F2001", "psy_0003-5033_2001_num_101_4_29575.pdf", range(10, 39), 100),
]

LINE_TOL = 5.0  # deux mots sont sur la même ligne si leurs centres sont à moins de 5 pt
ROW_MARGIN = 6.0  # marge verticale pour rattacher une ligne à un mot test


def find_header(words):
    """Repère l'en-tête « Mot test | Réponse | % rép » et renvoie
    (abscisse de 'Mot', abscisse de 'Réponse', abscisse de '%', bas de l'en-tête)."""
    for w in words:
        if w[4] != "Mot":
            continue
        same_line = [v for v in words if abs(v[1] - w[1]) < LINE_TOL]
        texts = {v[4]: v for v in same_line}
        if "test" in texts and "Réponse" in texts:
            # Le signe « % » est parfois mal lu par l'OCR (« 7o ») : on prend
            # le premier mot situé à droite de « Réponse » sur la même ligne.
            right = sorted(v for v in same_line if v[0] > texts["Réponse"][2])
            if right:
                return w[0], texts["Réponse"][0], right[0][0], w[3]
    return None


def group_lines(words):
    """Regroupe des mots en lignes. Renvoie une liste de (y_centre, [mots])."""
    words = sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    lines = []
    for w in words:
        yc = (w[1] + w[3]) / 2
        if lines and abs(yc - lines[-1][0]) < LINE_TOL:
            lines[-1][1].append(w)
        else:
            lines.append((yc, [w]))
    return [(y, sorted(ws, key=lambda w: w[0])) for y, ws in lines]


def split_overlaps(lines):
    """Si deux mots d'une même ligne se chevauchent horizontalement, l'OCR a
    superposé deux lignes du tableau : on les sépare. Renvoie aussi le nombre
    de séparations effectuées (pour le signaler)."""
    out, n_split = [], 0
    for y, ws in lines:
        current = [ws[0]]
        for w in ws[1:]:
            if w[0] < current[-1][2] - 2:  # commence avant la fin du mot précédent
                out.append((y, current))
                current = [w]
                n_split += 1
            else:
                current.append(w)
        out.append((y, current))
    return out, n_split


def parse_percent(text):
    text = text.replace(",", ".").strip()
    return float(text) if re.fullmatch(r"\d{1,3}(\.\d)?", text) else None


def clean_response(raw):
    """« feuille(s) » -> « feuille » ; minuscules ; espaces normalisés."""
    r = re.sub(r"\([a-zé]{1,2}\)", "", raw)
    r = r.replace("œ", "oe").strip(" .;:")
    return re.sub(r"\s+", " ", r).lower()


def read_page(page):
    """Renvoie les entrées d'une page :
    liste de (mot_test ou None, [(texte_reponses, texte_pourcentage)], flags)."""
    words = page.get_text("words")
    header = find_header(words)
    if header is None:
        raise ValueError(f"page {page.number} : en-tête du tableau introuvable")
    x_stim, x_resp, x_pct, y_top = header
    # Sur la dernière page de l'annexe, le tableau est suivi du résumé : on s'arrête là.
    y_end = min([w[1] for w in words if w[4] in ("RESUME", "RÉSUMÉ")],
                default=page.rect.height - 40)
    body = [w for w in words if w[1] > y_top - 2 and w[3] < y_end]

    stim_w = [w for w in body if w[0] < x_resp - 15]
    pct_w = [w for w in body if w[0] >= x_pct - 12]
    resp_w = [w for w in body if x_resp - 15 <= w[0] < x_pct - 12]

    stim_lines = group_lines(stim_w)
    pct_lines = group_lines(pct_w)
    resp_lines, n_split = split_overlaps(group_lines(resp_w))

    # Bornes verticales de chaque entrée : du mot test au mot test suivant.
    # Les lignes situées avant le premier mot test continuent l'entrée de la
    # page précédente (mot test = None).
    starts = [(-1e9, None)] + [(y - ROW_MARGIN, " ".join(w[4] for w in ws)) for y, ws in stim_lines]
    entries = []
    for i, (y0, stim) in enumerate(starts):
        y1 = starts[i + 1][0] if i + 1 < len(starts) else 1e9
        resp = [(y, " ".join(w[4] for w in ws)) for y, ws in resp_lines if y0 <= y < y1]
        pct = [(y, " ".join(w[4] for w in ws)) for y, ws in pct_lines if y0 <= y < y1]
        if stim is None and not resp and not pct:
            continue
        flags = []
        if len(resp) == len(pct):
            rows = [(r[1], p[1]) for r, p in zip(resp, pct)]
        else:
            # Repli : chaque ligne de réponses prend le pourcentage le plus proche.
            flags.append(f"lignes_reponses={len(resp)}_pourcentages={len(pct)}")
            rows = []
            for y, text in resp:
                nearest = min(pct, key=lambda p: abs(p[0] - y)) if pct else (0, "")
                rows.append((text, nearest[1]))
        entries.append((stim, rows, flags))
    if n_split:
        # On ne sait pas quelle entrée est touchée : on les marque toutes sur la page.
        for e in entries:
            e[2].append("chevauchement_ocr_sur_la_page")
    return entries


def check_entry(rows, n_subjects):
    """Contrôles de cohérence sur une entrée complète. Renvoie une liste de flags."""
    flags = []
    pcts = [p for _, p in rows]
    if any(p is None for p in pcts):
        flags.append("pourcentage_illisible")
    known = [p for p in pcts if p is not None]
    if any(b > a for a, b in zip(known, known[1:])):
        flags.append("pourcentages_non_decroissants")
    if len(rows) > 6:
        flags.append("plus_de_6_rangs")
    for p in known:
        # Un pourcentage doit correspondre à un nombre entier de participants.
        k = round(p * n_subjects / 100)
        if abs(k * 100 / n_subjects - p) > 0.11:
            flags.append("pourcentage_incompatible_avec_n")
            break
    return flags


def extract_source(source_id, filename, pages, n_subjects):
    doc = pymupdf.open(ROOT / "sources" / filename)
    merged = []  # liste de [mot_test, page, rows, flags]
    for pno in pages:
        for stim, rows, flags in read_page(doc[pno]):
            same = merged and (stim is None or stim.lower() == merged[-1][0].lower())
            if same:  # suite de l'entrée précédente (changement de page)
                merged[-1][2].extend(rows)
                merged[-1][3].extend(flags)
            elif stim is None:
                raise ValueError(f"{source_id} page {pno} : lignes sans mot test")
            else:
                merged.append([stim, pno + 1, list(rows), list(flags)])

    out = []
    for stim, page, rows, flags in merged:
        parsed = [(text, parse_percent(pct)) for text, pct in rows]
        flags = sorted(set(flags + check_entry(parsed, n_subjects)))
        order = 0
        for rank, (text, pct) in enumerate(parsed, start=1):
            for raw in text.split(","):
                raw = raw.strip()
                if not raw:
                    continue
                order += 1
                out.append({
                    "source": source_id,
                    "page_pdf": page,
                    "stimulus_raw": stim,
                    "stimulus": stim.lower(),
                    "rank": rank,              # rang de la ligne (1 = réponse la plus fréquente)
                    "order": order,            # ordre d'apparition dans le tableau
                    "percent": "" if pct is None else pct,
                    "response_raw": raw,
                    "response": clean_response(raw),
                    "anomalies": ";".join(flags),
                })
    return out


def main():
    rows = []
    for source_id, filename, pages, n in SOURCES:
        part = extract_source(source_id, filename, pages, n)
        stims = {r["stimulus"] for r in part}
        flagged = {r["stimulus"] for r in part if r["anomalies"]}
        print(f"{source_id} : {len(stims)} mots tests, {len(part)} réponses, "
              f"{len(flagged)} mots tests avec anomalie signalée")
        rows.extend(part)
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
