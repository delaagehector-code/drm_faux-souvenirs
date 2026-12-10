"""Analyse de l'expérience DRM (faux souvenirs, 1 contre 6 associés).

Usage :
    py analysis/analyse.py               # vraies données, dossier data/
    py analysis/analyse.py --simulation  # données simulées (analysis/simulation/)

Étapes :
1. Lecture des fichiers .csv : on ignore les fichiers incomplets et, pour un
   même numéro de participant, on ne garde que le premier fichier complet.
2. Exclusions annoncées à l'avance : participants qui ont noté des mots ;
   participants qui ne disent pas plus souvent « vu » aux mots étudiés qu'aux
   mots nouveaux.
3. Description : proportion de « vu » par participant et par condition,
   figure avec moyennes et intervalles de confiance à 95 %.
4. Tests : test t apparié sur les leurres, 6 contre 1 associé (test principal) ;
   leurres contre mots nouveaux (test secondaire), complété par le d′
   (Hautus, 1995) ; d de Cohen pour données appariées ; régression logistique
   mixte (participants et thèmes en effets aléatoires) en complément.
"""

import argparse
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # écrit les figures dans des fichiers, sans fenêtre
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM

ROOT = Path(__file__).resolve().parent.parent
N_TEST = 72  # nombre d'items au test

# Noms courts des cinq conditions, dans l'ordre d'affichage.
CONDITIONS = ["leurre_1", "leurre_6", "etudie_1", "etudie_6", "nouveau"]


# ---------------------------------------------------------------- lecture

def file_time(path):
    """Date-heure de la session, lue dans le nom du fichier (date-AAAAMMJJ-HHMMSS)."""
    match = re.search(r"_date-(\d{8}-\d{6})", path.name)
    return match.group(1) if match else path.name


def load(folder):
    """Lit les fichiers et renvoie (données des sessions retenues, remarques)."""
    sessions, notes, seen = [], [], set()
    for path in sorted(folder.glob("*.csv"), key=file_time):
        d = pd.read_csv(path, dtype=str, keep_default_na=False)
        complete = (d["phase"] == "test").sum() == N_TEST and (d["word"] == "noticed").any()
        if not complete:
            notes.append(f"fichier incomplet, ignoré : {path.name}")
            continue
        subject = d["subject_id"].iloc[0]
        if subject in seen:
            notes.append(f"doublon du participant {subject}, ignoré : {path.name}")
            continue
        seen.add(subject)
        sessions.append(d)
    if not sessions:
        raise SystemExit(f"Aucun fichier complet dans {folder}")
    return pd.concat(sessions, ignore_index=True), notes


def condition(row):
    """Condition d'un item du test, par exemple « leurre_6 »."""
    if row["item_type"] == "new_unrelated":
        return "nouveau"
    kind = "leurre" if row["item_type"] == "critical_lure" else "etudie"
    return f"{kind}_{row['n_assoc']}"


# ---------------------------------------------------------- statistiques

def mean_ci(values):
    """Moyenne et intervalle de confiance à 95 % (loi de Student)."""
    values = np.asarray(values, dtype=float)
    m = values.mean()
    half = stats.t.ppf(0.975, len(values) - 1) * stats.sem(values)
    return m, m - half, m + half


def paired_test(a, b, label):
    """Test t apparié de a contre b, avec d de Cohen (dz) ; affiche le résultat."""
    diff = np.asarray(a) - np.asarray(b)
    t, p = stats.ttest_rel(a, b)
    m, low, high = mean_ci(diff)
    dz = diff.mean() / diff.std(ddof=1)
    p_text = "p < 0.0001" if p < 0.0001 else f"p = {p:.4f}"
    print(f"{label}\n"
          f"  différence moyenne = {m:.3f}  IC 95 % [{low:.3f} ; {high:.3f}]\n"
          f"  t({len(diff) - 1}) = {t:.2f}   {p_text}   d de Cohen (dz) = {dz:.2f}")


def d_prime(test):
    """d′ par participant : z(P « vu » à un type de mot) − z(P « vu » aux mots nouveaux).

    0 = le participant ne distingue pas ces mots des mots nouveaux. Correction
    log-linéaire (Hautus, 1995) : P = (« vu » + 0,5) / (n + 1), pour éviter les
    proportions de 0 ou 1, dont le z est infini.
    """
    t = test[["subject_id", "condition", "item_type", "old"]].copy()
    pooled = t[t["item_type"] == "critical_lure"].assign(condition="leurres")  # 1 et 6 réunis
    counts = pd.concat([t, pooled]).groupby(["subject_id", "condition"])["old"].agg(["sum", "count"])
    z = pd.Series(stats.norm.ppf((counts["sum"] + 0.5) / (counts["count"] + 1)), index=counts.index).unstack()
    return z.drop(columns="nouveau").sub(z["nouveau"], axis=0)


def mixed_model(test):
    """Régression logistique mixte sur les leurres : « vu » selon 1 ou 6 associés,
    avec un effet aléatoire par participant et par thème."""
    lures = test[test["item_type"] == "critical_lure"].copy()
    lures["six"] = (lures["n_assoc"] == "6").astype(int)
    model = BinomialBayesMixedGLM.from_formula(
        "old ~ six",
        {"participant": "0 + C(subject_id)", "theme": "0 + C(theme_id)"},
        lures)
    fit = model.fit_vb()
    coef, sd = fit.fe_mean[1], fit.fe_sd[1]
    print("Régression logistique mixte (leurres ; participants et thèmes aléatoires)\n"
          f"  effet de 6 contre 1 associé : {coef:.2f} (logit), écart-type {sd:.2f}\n"
          f"  rapport de cotes = {np.exp(coef):.2f}  "
          f"intervalle ±1,96 é.-t. [{np.exp(coef - 1.96 * sd):.2f} ; {np.exp(coef + 1.96 * sd):.2f}]")


# ---------------------------------------------------------------- figure

def plot(rates, path):
    """Proportion de « vu » : une ligne grise par participant, moyenne et IC 95 % en noir."""
    x = {"leurre_1": 0, "leurre_6": 1, "etudie_1": 2.5, "etudie_6": 3.5, "nouveau": 5}
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for _, r in rates.iterrows():
        ax.plot([0, 1], [r["leurre_1"], r["leurre_6"]], color="0.75", lw=0.8)
        ax.plot([2.5, 3.5], [r["etudie_1"], r["etudie_6"]], color="0.75", lw=0.8)
        ax.plot([5], [r["nouveau"]], "o", color="0.75", ms=3)
    for c in CONDITIONS:
        m, low, high = mean_ci(rates[c])
        ax.errorbar(x[c], m, yerr=[[m - low], [high - m]], fmt="o", color="black", capsize=4)
    ax.set_xticks(list(x.values()), ["1 associé", "6 associés", "1 associé", "6 associés", ""])
    for pos, text in [(0.5, "Leurres critiques"), (3, "Mots étudiés"), (5, "Mots nouveaux")]:
        ax.text(pos, -0.17, text, ha="center", transform=ax.get_xaxis_transform())
    ax.set_ylim(0, 1)
    ax.set_ylabel("Proportion de réponses « vu »")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    print(f"Figure enregistrée : {path.relative_to(ROOT)}")


def plot_themes(test, path):
    """Proportion de « vu » à chaque leurre, avec 1 associé (cercle vide) et 6 (cercle plein)."""
    lures = test[test["item_type"] == "critical_lure"]
    by_theme = lures.pivot_table(index="word", columns="n_assoc", values="old", aggfunc="mean")
    by_theme = by_theme.sort_values("6")
    y = np.arange(len(by_theme))
    fig, ax = plt.subplots(figsize=(6, 7))
    ax.hlines(y, by_theme["1"], by_theme["6"], color="0.75", lw=1)
    ax.plot(by_theme["1"], y, "o", mfc="white", mec="black", label="1 associé étudié")
    ax.plot(by_theme["6"], y, "o", color="black", label="6 associés étudiés")
    ax.set_yticks(y, by_theme.index)
    ax.set_xlim(0, 1)
    ax.set_xlabel("Proportion de réponses « vu » au leurre")
    ax.legend(loc="lower right", frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    print(f"Figure enregistrée : {path.relative_to(ROOT)}")


def reaction_times(test):
    """Temps de réponse médian par participant, puis moyenne sur les participants."""
    labels = {("studied", "old"): "mot étudié, « vu »",
              ("critical_lure", "old"): "leurre, « vu » (faux souvenir)",
              ("critical_lure", "new"): "leurre, « pas vu »",
              ("new_unrelated", "new"): "mot nouveau, « pas vu »"}
    t = test.assign(rt=test["rt_ms"].astype(float))
    medians = t.groupby(["subject_id", "item_type", "response"])["rt"].median()
    print("\nTemps de réponse (médiane par participant, moyenne des participants) :")
    for (item_type, response), label in labels.items():
        values = medians.xs((item_type, response), level=("item_type", "response"))
        print(f"  {label:<32} {values.mean():5.0f} ms  ({len(values)} participants)")


# ------------------------------------------------------------------ main

def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--simulation", action="store_true", help="analyser les données simulées")
    args = parser.parse_args()

    if args.simulation:
        folder, figures = ROOT / "analysis" / "simulation", ROOT / "analysis" / "figures_simulation"
        print("=" * 60 + "\n  DONNÉES SIMULÉES — ces résultats ne sont pas réels\n" + "=" * 60)
    else:
        folder, figures = ROOT / "data", ROOT / "analysis" / "figures"
    figures.mkdir(parents=True, exist_ok=True)

    # 1. Lecture
    data, notes = load(folder)
    data["subject_id"] = data["subject_id"].astype(int)  # pour trier 2 avant 10
    for note in notes:
        print(note)
    subjects = data.groupby("subject_id")[["version", "warn"]].first()
    print(f"\n{len(subjects)} participants avec un fichier complet ; "
          f"version A : {(subjects['version'] == 'A').sum()}, B : {(subjects['version'] == 'B').sum()}")

    # Réponses libres (« avez-vous remarqué quelque chose ? »)
    print("\nRéponses à « avez-vous remarqué quelque chose ? » :")
    for _, r in data[data["word"] == "noticed"].sort_values("subject_id").iterrows():
        print(f"  {r['subject_id']:>3} : {r['response']}")

    # Proportion de « vu » par participant et par condition.
    test = data[data["phase"] == "test"].copy()
    test["old"] = (test["response"] == "old").astype(int)
    test["condition"] = test.apply(condition, axis=1)
    rates = test.pivot_table(index="subject_id", columns="condition", values="old", aggfunc="mean")[CONDITIONS]

    # 2. Exclusions
    noted = set(data.loc[(data["word"] == "noted_words") & (data["response"] == "yes"), "subject_id"])
    hits = test[test["item_type"] == "studied"].groupby("subject_id")["old"].mean()
    no_memory = set(hits.index[hits <= rates["nouveau"]])
    warned = set(subjects.index[subjects["warn"] == "true"])
    print("\nExclusions :")
    print(f"  ont noté des mots : {sorted(noted) or 'aucun'}")
    print(f"  mots étudiés pas plus reconnus que les nouveaux : {sorted(no_memory) or 'aucun'}")
    if warned:
        print(f"  avertis du piège (option -warn), analysés à part : {sorted(warned)}")
    keep = [s for s in rates.index if s not in noted | no_memory | warned]
    print(f"  → {len(keep)} participants analysés")
    rates_kept, test_kept = rates.loc[keep], test[test["subject_id"].isin(keep)]

    # 3. Description
    print("\nProportion moyenne de « vu » [IC 95 %] :")
    for c in CONDITIONS:
        m, low, high = mean_ci(rates_kept[c])
        print(f"  {c:<9} {m:.2f}  [{low:.2f} ; {high:.2f}]")
    plot(rates_kept, figures / "proportion_vu.png")
    plot_themes(test_kept, figures / "leurres_par_theme.png")
    reaction_times(test_kept)

    # 4. Tests
    print()
    paired_test(rates_kept["leurre_6"], rates_kept["leurre_1"],
                "Test principal : leurres, 6 contre 1 associé (test t apparié)")
    lures = (rates_kept["leurre_1"] + rates_kept["leurre_6"]) / 2
    paired_test(lures, rates_kept["nouveau"],
                "Test secondaire : leurres (toutes conditions) contre mots nouveaux")

    # d′ : discrimination par rapport aux mots nouveaux, sans la tendance à dire « vu ».
    dp = d_prime(test_kept)
    print("\nd′ par rapport aux mots nouveaux (0 = pas de différence) [IC 95 %] :")
    for c in ["leurres", "leurre_1", "leurre_6", "etudie_1", "etudie_6"]:
        m, low, high = mean_ci(dp[c])
        print(f"  {c:<9} {m:.2f}  [{low:.2f} ; {high:.2f}]")
    t, p = stats.ttest_1samp(dp["leurres"], 0)
    p_text = "p < 0.0001" if p < 0.0001 else f"p = {p:.4f}"
    print(f"  d′ des leurres contre 0 : t({len(dp) - 1}) = {t:.2f}   {p_text}   "
          f"d de Cohen = {dp['leurres'].mean() / dp['leurres'].std(ddof=1):.2f}")
    print()
    mixed_model(test_kept)

    if warned:
        print("\nParticipants avertis du piège (description seulement) :")
        print(rates.loc[sorted(warned)].round(2).to_string())


if __name__ == "__main__":
    main()
