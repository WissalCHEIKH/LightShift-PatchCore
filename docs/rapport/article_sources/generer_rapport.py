"""Génère les tableaux, les chiffres et les figures du rapport LaTeX à partir des résultats du protocole.

    python report/generer_rapport.py --results results/protocol
    cd report && latexmk -xelatex rapport.tex

Tous les nombres du rapport viennent d'ici : rien n'est recopié à la main. Relancer le script quand
de nouvelles graines sont ajoutées met à jour chiffres, tableaux, figures et verdicts des hypothèses.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
GEN = HERE / "generated"
FIG = HERE / "figures"

SHIFT_FR = {"brightness": "Luminosité", "contrast": "Contraste", "gamma": "Gamma",
            "color_temperature": "Temp. de couleur", "shading": "Ombrage"}
SHIFT_ORDER = list(SHIFT_FR)
CATS = ["metal_nut", "screw", "transistor", "carpet"]
VARIANT_FR = {"vanilla": "Vanilla", "instance_norm": "B2-Instance Norm", "adabn": "B2-AdaBN", "coral": "B2-CORAL",
              "flatfield": "B2-Flat-field", "b1": "B1", "b1_coral": "B1+B2-CORAL"}
METHOD_ORDER = ["Vanilla", "B3", "B2-Instance Norm", "B2-Instance Norm+B3", "B2-AdaBN", "B2-AdaBN+B3", "B2-CORAL",
                "B2-CORAL+B3", "B2-Flat-field", "B2-Flat-field+B3", "B1", "B1+B3", "B1+B2-CORAL", "B1+B2-CORAL+B3"]

# Couleurs : trois emplacements de la palette catégorielle validée (tous les couples passent), gris pour le reste.
C_VAN, C_B3, C_SEL, C_OTHER, C_TEXT, C_GRID = "#f47230", "#257de0", "#00b894", "#b3b3b3", "#191919", "#e6e6e6"


# ----------------------------------------------------------------------------- formatage
def num(x, d=3) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "--"
    return f"{x:.{d}f}".replace(".", "{,}").replace("-", "−")


def pct(x, d=1) -> str:
    return num(100 * x, d) + "\\,\\%"


def ci(v, lo, hi, d=3) -> str:
    return f"{num(v, d)} {{\\footnotesize [{num(lo, d)} ; {num(hi, d)}]}}"


def tex(s: str) -> str:
    return str(s).replace("_", "\\_").replace("%", "\\%").replace("&", "\\&")


def cat(s: str) -> str:
    return f"\\texttt{{{tex(s)}}}"


def table(path: Path, cols: str, header: list[str], rows: list[list[str]], small=True):
    lines = []
    if small:
        lines.append("\\small")
    lines += [f"\\begin{{tabular}}{{{cols}}}", "\\toprule", " & ".join(header) + " \\\\", "\\midrule"]
    for r in rows:
        lines.append(r if isinstance(r, str) else " & ".join(r) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------- figures
def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#8a8a8a", "axes.linewidth": 0.6,
        "axes.labelcolor": C_TEXT, "xtick.color": "#4d4d4d", "ytick.color": "#4d4d4d", "axes.titlesize": 9.5,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "figure.dpi": 150,
        "pdf.fonttype": 42,
    })


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", dpi=170)
    plt.close(fig)


def fig_recall_fpr(boot: pd.DataFrame, selected: str, alpha: float):
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    ax.axvline(alpha, color="#8a8a8a", lw=0.8, ls=(0, (3, 3)))
    ax.text(alpha + 0.004, 0.02, f"α = {alpha:g}".replace(".", ","), color="#666666", fontsize=8,
            transform=ax.get_xaxis_transform())
    key = {"Vanilla": C_VAN, "B3": C_B3, selected: C_SEL}
    for _, r in boot.iterrows():
        col = key.get(r.method, C_OTHER)
        z = 3 if r.method in key else 2
        ax.errorbar(r.fpr, r.recall, xerr=[[r.fpr - r.fpr_ci_low], [r.fpr_ci_high - r.fpr]],
                    yerr=[[r.recall - r.recall_ci_low], [r.recall_ci_high - r.recall]], fmt="o", ms=5.5 if r.method in key else 4,
                    color=col, ecolor=col, elinewidth=1, capsize=0, zorder=z, mec="white", mew=0.8)
    # étiquettes directes : à droite de la barre d'erreur horizontale ; quelques placements fixés à la main
    manual = {selected: (None, -0.0135, "left"), "B3": (None, -0.0075, "after"), "Vanilla": (None, 0.0075, "right"),
              "B2-Flat-field": (None, -0.0095, "right")}
    placed = []
    for _, r in boot.sort_values("recall", ascending=False).iterrows():
        strong = r.method in key
        if r.method in manual:
            _, dy, ha = manual[r.method]
            x = {"left": r.fpr - 0.045, "after": r.fpr_ci_high + 0.006, "right": r.fpr_ci_high}[ha]
            ha = "left" if ha == "after" else ha
            y = r.recall + dy
        else:
            x, y, ha = r.fpr_ci_high + 0.006, r.recall, "left"
            for _ in range(30):
                if all(abs(x - px) > 0.06 or abs(y - py) > 0.0062 for px, py in placed):
                    break
                y -= 0.003
        placed.append((x, y))
        ax.text(x, y, r.method, fontsize=7.8 if strong else 6.8, va="center", ha=ha,
                color=C_TEXT if strong else "#6b6b6b", fontweight="bold" if strong else "normal", zorder=4)
    ax.set_xlabel("Taux de fausses alertes (FPR) sur les pièces saines")
    ax.set_ylabel("Rappel (défauts détectés)")
    ax.grid(True, color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_xlim(0, max(0.62, boot.fpr_ci_high.max() + 0.03))
    save(fig, "fig_rappel_fpr")


def grouped_bars(ax, groups, series, values, colors, ylabel, ref=None, ref_label=None, fmt="{:.2f}"):
    n = len(series)
    w = 0.8 / n
    x = np.arange(len(groups))
    for i, (s, c) in enumerate(zip(series, colors)):
        v = values[i]
        bars = ax.bar(x + (i - (n - 1) / 2) * w, v, w - 0.03, color=c, label=s, zorder=2)
        for b, val in zip(bars, v):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.008, fmt.format(val).replace(".", ","),
                    ha="center", va="bottom", fontsize=6.5, color="#4d4d4d")
    if ref is not None:
        ax.axhline(ref, color="#8a8a8a", lw=0.8, ls=(0, (3, 3)), zorder=1)
        ax.text(1.005, ref, ref_label, color="#666666", fontsize=7.5, ha="left", va="center", transform=ax.get_yaxis_transform())
    ax.set_xticks(x, groups)
    ax.set_ylabel(ylabel)
    ax.yaxis.grid(True, color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.13), ncol=n, fontsize=7.8, handlelength=1.2)


def fig_fpr_by_shift(by_shift: pd.DataFrame, selected: str, alpha: float):
    t = by_shift[by_shift.role == "test"].set_index(["method", "shift"])
    methods = ["Vanilla", "B3", selected]
    vals = [[t.loc[(m, s), "fpr_mean"] for s in SHIFT_ORDER] for m in methods]
    fig, ax = plt.subplots(figsize=(6.4, 2.9))
    grouped_bars(ax, [SHIFT_FR[s] for s in SHIFT_ORDER], methods, vals, [C_VAN, C_B3, C_SEL],
                 "FPR moyen (test)", ref=alpha, ref_label=f"α = {alpha:g}".replace(".", ","))
    ax.set_ylim(0, max(max(v) for v in vals) * 1.12)
    save(fig, "fig_fpr_par_eclairage")


def fig_qr4(qr4: pd.DataFrame, selected: str, alpha: float):
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.5), sharex=True)
    for m, c, mk in (("B3", C_B3, "o"), (selected, C_SEL, "s")):
        g = qr4[(qr4.method == m) & (qr4.n >= 10)].sort_values("n")
        axes[0].plot(g.n, g.fpr_mean, marker=mk, ms=4, lw=2, color=c, label=m)
        axes[0].plot(g.n, g.fpr_p90, marker=mk, ms=3.5, lw=1.2, ls=(0, (3, 2)), color=c)
        axes[1].plot(g.n, g.recall_mean, marker=mk, ms=4, lw=2, color=c, label=m)
    axes[0].axhline(alpha, color="#8a8a8a", lw=0.8, ls=(0, (1, 2)))
    axes[0].set_ylabel("FPR (trait plein : moyenne,\npointillés : 90ᵉ centile)")
    axes[1].set_ylabel("Rappel moyen")
    for a in axes:
        a.set_xlabel("Images de calibration n")
        a.grid(True, color=C_GRID, lw=0.6)
        a.set_axisbelow(True)
        a.set_xticks(sorted(qr4[qr4.n >= 10].n.unique()))
    axes[1].legend(fontsize=7.5, loc="lower right")
    fig.tight_layout()
    save(fig, "fig_qr4")


def fig_exchangeability(ex: pd.DataFrame, selected: str, alpha: float):
    g = ex.groupby(["method", "tested_on", "calibrated_on"]).fpr.mean()
    groups = ["intensité 2", "intensité 3"]
    series, vals, cols = [], [], []
    for m, c in (("B3", C_B3), (selected, C_SEL)):
        for cal, light in (("même intensité", False), ("intensité 1", True)):
            series.append(f"{m}, limite {'calibrée sous l’intensité 1' if light else 'recalibrée sur place'}")
            vals.append([g.get((m, t, cal), np.nan) for t in groups])
            cols.append(c if not light else (0.55 * np.array(matplotlib.colors.to_rgb(c)) + 0.45))
    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    n = len(series)
    w = 0.8 / n
    x = np.arange(len(groups))
    for i, (s, c) in enumerate(zip(series, cols)):
        hatch = "////" if "intensité 1" in s else None
        bars = ax.bar(x + (i - (n - 1) / 2) * w, vals[i], w - 0.03, color=c, label=s, zorder=2, hatch=hatch,
                      edgecolor="white", lw=0)
        for b, val in zip(bars, vals[i]):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.012, f"{val:.2f}".replace(".", ","), ha="center",
                    fontsize=6.8, color="#4d4d4d")
    ax.axhline(alpha, color="#8a8a8a", lw=0.8, ls=(0, (3, 3)))
    ax.text(1.005, alpha, f"α = {alpha:g}".replace(".", ","), fontsize=7.5, color="#666666", ha="left", va="center",
            transform=ax.get_yaxis_transform())
    ax.set_xticks(x, ["Testé sous l’intensité 2", "Testé sous l’intensité 3"])
    ax.set_ylabel("FPR moyen (test)")
    ax.set_ylim(0, 1.05)
    ax.yaxis.grid(True, color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(fontsize=7, loc="upper left", ncol=1)
    save(fig, "fig_echangeabilite")


def fig_qr2(qr2: pd.DataFrame):
    q = qr2.set_index("shift").loc[SHIFT_ORDER]
    fig, ax = plt.subplots(figsize=(6.4, 2.7))
    y = np.arange(len(q))[::-1]
    for (col, lab, c, mk) in (("f1_source_threshold", "F1, limite d'origine (Vanilla)", C_VAN, "o"),
                              ("f1_b3", "F1, limite recalibrée (B3)", C_B3, "s"),
                              ("f1_oracle", "F1 oracle (meilleure limite a posteriori)", "#6b6b6b", "D")):
        ax.scatter(q[col], y, color=c, marker=mk, s=28, zorder=3, label=lab, edgecolor="white", lw=0.6)
    for yi, (_, r) in zip(y, q.iterrows()):
        ax.plot([r.f1_source_threshold, r.f1_oracle], [yi, yi], color="#cfcfcf", lw=2, zorder=1)
        ax.text(1.0, yi, f"AUROC {r.auroc_clean:.3f} → {r.auroc_shifted:.3f}".replace(".", ","), fontsize=7,
                va="center", ha="left", color="#4d4d4d", transform=ax.get_yaxis_transform())
    ax.set_yticks(y, [SHIFT_FR[s] for s in q.index])
    ax.set_xlabel("F1 moyen (test)")
    ax.xaxis.grid(True, color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(fontsize=7.2, loc="upper center", bbox_to_anchor=(0.45, 1.25), ncol=3, handletextpad=0.3, columnspacing=1)
    save(fig, "fig_qr2")


def fig_shading(sev: pd.DataFrame, selected: str):
    fig, ax = plt.subplots(figsize=(4.2, 2.5))
    for m, c, mk in (("Vanilla", C_VAN, "o"), ("B3", C_B3, "s"), (selected, C_SEL, "D")):
        g = sev[sev.method == m].sort_values("severity")
        ax.plot(g.severity, g.recall, marker=mk, ms=4.5, lw=2, color=c, label=m)
    ax.set_xticks([1, 2, 3], ["faible (1)", "moyenne (2)", "forte (3)"])
    ax.set_xlabel("Intensité de l'ombrage")
    ax.set_ylabel("Rappel (test)")
    ax.grid(True, color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(fontsize=7.5, loc="lower left")
    save(fig, "fig_ombrage")


# ----------------------------------------------------------------------------- analyses
def conformal_threshold(cal, alpha):
    cal = np.sort(np.asarray(cal))
    n = len(cal)
    k = math.ceil((n + 1) * (1 - alpha))
    return (math.inf if k > n else float(cal[k - 1])), k


def worked_example(scores, alpha, seed, category, condition) -> dict:
    cal = scores[(scores.role == "calibration") & (scores.state == "adapted") & (scores.variant == "vanilla") &
                 (scores.seed == seed) & (scores.category == category) & (scores.condition == condition)].score
    thr, k = conformal_threshold(cal, alpha)
    t = scores[(scores.role == "test") & (scores.state == "adapted") & (scores.variant == "vanilla") &
               (scores.seed == seed) & (scores.category == category) & (scores.condition == condition)]
    pred = t.score > thr
    tp = int(((t.label == 1) & pred).sum()); fn = int(((t.label == 1) & ~pred).sum())
    fp = int(((t.label == 0) & pred).sum()); tn = int(((t.label == 0) & ~pred).sum())
    return dict(seed=seed, category=category, condition=condition, n=len(cal), k=k, thr=thr, tp=tp, fp=fp, tn=tn, fn=fn,
                low=np.sort(cal.to_numpy())[:3], high=np.sort(cal.to_numpy())[-3:])


def ablation_tables(results: Path):
    files = sorted(results.glob("ablations/*/ablations.csv"))
    if not files:
        return None, []
    a = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    a["group"] = np.where(a.condition == "clean", "origine", "modifié")
    a["setting"] = a.setting.astype(str).str.replace(r"n = \d+ \(toutes\)", "toutes", regex=True)
    return a, sorted(a.category.unique())


def hypotheses(R) -> list[tuple[str, str, str, str]]:
    """(id, question, verdict, preuve). Verdicts calculés à partir des résultats, mêmes règles que docs/HYPOTHESES.md."""
    out = []
    q1 = R["qr1"].set_index(["layer", "performance_drop"])
    rho = q1.loc[("layer2", "auroc_drop"), "spearman_rho"]
    d2, d3 = q1.loc[("layer2", "auroc_drop"), "drift_mean"], q1.loc[("layer3", "auroc_drop"), "drift_mean"]
    v = "confirmée" if rho >= 0.5 and d2 > d3 else ("réfutée" if rho < 0.3 or d3 > d2 else "non tranchée")
    out.append(("H1", "QR1 : la dérive de la couche 2 explique la baisse",
                v, f"$\\rho$ = {num(rho, 2)} (couche 2, AUROC) ; dérive couche 2 {num(d2, 2)} contre couche 3 {num(d3, 2)}"))

    q2 = R["qr2"].set_index("shift")
    van = R["overall"].query("method == 'Vanilla' and role == 'test'").iloc[0]
    drops = q2.auroc_drop
    big = int((drops > 0.05).sum())
    v = "confirmée" if big == 0 and van.fpr_mean > 0.5 else ("réfutée" if big >= 3 or van.fpr_mean < 0.3 else "non tranchée")
    worst = drops.idxmax()
    out.append(("H2", "QR2 : surtout un problème de seuil", v,
                f"baisse d'AUROC $\\leq$ {num(drops.max(), 3)} ; FPR de Vanilla {num(van.fpr_mean, 2)} ; plus forte baisse : "
                f"{SHIFT_FR[worst].lower()} (l'exception attendue pour l'ombrage "
                f"{'se vérifie' if worst == 'shading' and drops['shading'] > 0.05 else 'ne se vérifie pas nettement'})"))

    bs = R["by_shift"].query("role == 'test'").set_index(["method", "shift"])
    b3f = {s: bs.loc[("B3", s), "fpr_mean"] for s in SHIFT_ORDER}
    over = [SHIFT_FR[s].lower() for s, f in b3f.items() if f > 0.15]
    out.append(("H3a", "QR3 : B3 ramène le FPR $\\leq$ 0,15 partout", "réfutée" if over else "confirmée",
                f"FPR de B3 entre {num(min(b3f.values()), 2)} et {num(max(b3f.values()), 2)} ; au-dessus de 0,15 : "
                f"{', '.join(over) if over else 'aucune famille'}"))

    au = {m: {s: bs.loc[(m, s), "auroc_mean"] for s in ("color_temperature", "shading")}
          for m in ("Vanilla", "B2-AdaBN", "B2-CORAL", "B2-Instance Norm")}
    both = [m for m in ("B2-AdaBN", "B2-CORAL") if all(au[m][s] > au["Vanilla"][s] for s in ("color_temperature", "shading"))]
    out.append(("H3b", "QR3 : AdaBN ou CORAL améliore l'AUROC (jaune et ombrage)", "confirmée" if both else "réfutée",
                f"temp. de couleur : Vanilla {num(au['Vanilla']['color_temperature'])}, CORAL {num(au['B2-CORAL']['color_temperature'])}, "
                f"AdaBN {num(au['B2-AdaBN']['color_temperature'])} ; ombrage : Vanilla {num(au['Vanilla']['shading'])}, "
                f"CORAL {num(au['B2-CORAL']['shading'])} ; Instance Norm {num(au['B2-Instance Norm']['shading'])} "
                f"(ombrage) aide {'plus' if au['B2-Instance Norm']['shading'] > au['B2-CORAL']['shading'] else 'moins'}"))

    ov = R["overall"].query("role == 'test'").set_index("method")
    b1_gain = ov.loc["B1", "auroc_mean"] - ov.loc["Vanilla", "auroc_mean"]
    lofo = R.get("lofo_gap")
    if lofo is None:
        v, ev = "non tranchée", f"AUROC B1 {num(ov.loc['B1', 'auroc_mean'])} contre Vanilla {num(ov.loc['Vanilla', 'auroc_mean'])} ; ablation sans la famille testée absente"
    else:
        full, wo = lofo
        if b1_gain <= 0 and full <= 0:
            v = "réfutée"
        elif b1_gain > 0 and full > 0:
            v = "confirmée" if wo < full - 0.005 else "réfutée"
        else:  # le test et la validation des ablations ne vont pas dans le même sens
            v = "non tranchée"
        ev = (f"test : AUROC B1 {num(ov.loc['B1', 'auroc_mean'])} contre Vanilla {num(ov.loc['Vanilla', 'auroc_mean'])} ; "
              f"validation ({R['abl_cats_txt']}) : écart d'AUROC à Vanilla {num(full, 3)} avec la famille, {num(wo, 3)} sans")
    out.append(("H3c", "QR3 : B1 aide, surtout sur les familles vues", v, ev))

    sb = R["sel_vs_b3"].iloc[-1]
    lo, hi = sb.delta_f1_ci_low, sb.delta_f1_ci_high
    out.append(("H3d", "QR3 : la méthode retenue dépasse B3", "confirmée" if lo > 0 else "réfutée",
                f"$\\Delta$F1 = {num(sb.delta_f1_vs_B3)} [{num(lo)} ; {num(hi)}]"))

    q4 = R["qr4"].set_index(["method", "n"])
    p90 = q4.loc[("B3", 20), "fpr_p90"]
    p90s = q4.loc[(R["selected"], 20), "fpr_p90"]
    fin5 = q4.loc[("B3", 5), "finite_share"]
    out.append(("H4", "QR4 : n $\\geq$ 20 suffit (90\\textsuperscript{e} centile du FPR $\\leq$ 0,20)",
                "réfutée" if p90 > 0.20 or fin5 > 0 else "confirmée",
                f"n = 20 : 90\\textsuperscript{{e}} centile {num(p90, 2)} pour B3, {num(p90s, 2)} pour la méthode retenue ; n = 5 : seuil infini "
                f"({'toujours' if fin5 == 0 else 'pas toujours'})"))

    c = R["costs"].set_index("variant")
    base = c.loc["vanilla", "latency_p95_ms"]
    over = {v: c.loc[v, "latency_p95_ms"] / base - 1 for v in ("instance_norm", "adabn", "coral", "flatfield")}
    b1_lat = c.loc["b1", "latency_p95_ms"] / base - 1
    b1_fit = c.loc["b1", "fit_seconds"] / c.loc["vanilla", "fit_seconds"]
    bad = [VARIANT_FR[v] for v, o in over.items() if o > 0.05]
    out.append(("H5", "QR5 : B2 et B3 coûtent $<$ 5\\,\\% de latence", "réfutée en partie" if bad and len(bad) < 4 else ("réfutée" if bad else "confirmée"),
                f"surcoût p95 : " + ", ".join(f"{VARIANT_FR[v].replace('B2-', '')} {'+' if o >= 0 else ''}{num(100 * o, 1)}\\,\\%" for v, o in over.items())
                + f" ; B1 {'+' if round(b1_lat, 3) >= 0 else ''}{num(abs(100 * b1_lat) if round(b1_lat, 3) == 0 else 100 * b1_lat, 1)}\\,\\% en latence, construction $\\times${num(b1_fit, 1)}"))

    ex = R["exch"].groupby(["method", "tested_on", "calibrated_on"]).fpr.mean()
    f3 = ex.get(("B3", "intensité 3", "intensité 1"), np.nan)
    out.append(("H6", "Limite de B3 : la garantie ne tient plus si la lumière continue de dériver",
                "confirmée" if f3 > R["alpha"] else "réfutée",
                f"B3 calibré sous l'intensité 1, testé sous l'intensité 3 : FPR {num(f3, 2)} (recalibré : "
                f"{num(ex.get(('B3', 'intensité 3', 'même intensité'), np.nan), 2)})"))

    bc = R["by_cat"].query("role == 'test'").set_index(["method", "category"])
    if "carpet" in bc.index.get_level_values(1):
        def gain(cn):
            return max(bc.loc[(m, cn), "auroc_mean"] - bc.loc[("Vanilla", cn), "auroc_mean"]
                       for m in ("B2-Instance Norm", "B2-AdaBN", "B2-CORAL", "B2-Flat-field"))
        gc = gain("carpet")
        go = np.mean([gain(cn) for cn in CATS if cn != "carpet"])
        out.append(("H7", "Texture : B2 aide moins sur carpet", "confirmée" if gc < go else "réfutée",
                    f"meilleur gain d'AUROC de B2 : carpet {num(gc, 3)} contre {num(go, 3)} en moyenne sur les objets"))
    return out


# ----------------------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=Path("results/protocol"))
    ap.add_argument("--splits", type=Path, default=Path("data/splits"))
    args = ap.parse_args()
    res, S = args.results, args.results / "summary"
    GEN.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    style()

    study = json.loads((S / "study_summary.json").read_text(encoding="utf-8"))
    info = json.loads((res / "run_info.json").read_text(encoding="utf-8"))
    alpha, selected, seeds = study["alpha"], study["selected_method"], study["seeds"]
    R = {"alpha": alpha, "selected": selected}
    for k, f in (("overall", "summary_overall"), ("by_shift", "summary_by_shift"), ("by_cat", "summary_by_category"),
                 ("clean", "summary_clean"), ("pixel", "summary_pixel"), ("costs", "summary_costs"),
                 ("qr4", "qr4_calibration_size"), ("exch", "exchangeability"), ("qr1", "qr1_drift_correlation"),
                 ("qr2", "qr2_ranking_vs_calibration"), ("neg", "negative_results"), ("boot", "bootstrap_test_vs_vanilla"),
                 ("sel_vs_b3", "bootstrap_test_selected_vs_b3"), ("sel", "selection_validation"),
                 ("shade_def", "shading_missed_by_defect"), ("shade_sev", "shading_missed_by_severity")):
        R[k] = pd.read_csv(S / f"{f}.csv")
    scores = pd.read_csv(res / "scores.csv.gz")
    multi = len(seeds) > 1

    # --- macros (chiffres cités dans le texte)
    ov = R["overall"].query("role == 'test'").set_index("method")
    boot = R["boot"].set_index("method")
    sb = R["sel_vs_b3"].set_index("method").loc[selected]
    clean = R["clean"].query("role == 'test'").set_index("method")
    q2 = R["qr2"].set_index("shift")
    costs = R["costs"].set_index("variant")
    pix = R["pixel"].set_index(["variant", "group"])
    ex = R["exch"].groupby(["method", "tested_on", "calibrated_on"]).fpr.mean()
    q4 = R["qr4"].set_index(["method", "n"])
    sel_variant = {v: k for k, v in VARIANT_FR.items()}.get(selected.replace("+B3", ""), "vanilla")

    M = {
        "Graines": ", ".join(str(s) for s in seeds), "NGraines": str(len(seeds)),
        "NGrainesTexte": {1: "une graine", 2: "deux graines", 3: "trois graines"}.get(len(seeds), f"{len(seeds)} graines"),
        "Commit": info.get("git_commit", "")[:7], "Alpha": num(alpha, 2), "Selection": selected,
        "DureeMin": num(info.get("duration_minutes", float("nan")), 0),
        "GPU": tex(info.get("device_name", info.get("gpu", "GPU"))),
        "VanRecall": pct(ov.loc["Vanilla", "recall_mean"]), "VanFPR": pct(ov.loc["Vanilla", "fpr_mean"]),
        "VanFone": num(ov.loc["Vanilla", "f1_mean"]),
        "BtroisRecall": pct(ov.loc["B3", "recall_mean"]), "BtroisFPR": pct(ov.loc["B3", "fpr_mean"]),
        "BtroisFone": num(ov.loc["B3", "f1_mean"]),
        "SelRecall": pct(ov.loc[selected, "recall_mean"]), "SelFPR": pct(ov.loc[selected, "fpr_mean"]),
        "SelFone": num(ov.loc[selected, "f1_mean"]),
        "SelDeltaBtrois": num(sb.delta_f1_vs_B3), "SelDeltaBtroisLo": num(sb.delta_f1_ci_low),
        "SelDeltaBtroisHi": num(sb.delta_f1_ci_high),
        "SelDeltaVan": num(boot.loc[selected, "delta_f1_vs_Vanilla"]),
        "SelDeltaVanLo": num(boot.loc[selected, "delta_f1_ci_low"]), "SelDeltaVanHi": num(boot.loc[selected, "delta_f1_ci_high"]),
        "BtroisDeltaVan": num(boot.loc["B3", "delta_f1_vs_Vanilla"]),
        "BtroisDeltaVanLo": num(boot.loc["B3", "delta_f1_ci_low"]), "BtroisDeltaVanHi": num(boot.loc["B3", "delta_f1_ci_high"]),
        "VanAurocClean": num(clean.loc["Vanilla", "auroc_mean"]), "VanAurocShift": num(ov.loc["Vanilla", "auroc_mean"]),
        "VanFPRClean": pct(clean.loc["Vanilla", "fpr_mean"]),
        "SelAuroc": num(ov.loc[selected, "auroc_mean"]),
        "PerteBtrois": num(100 * (ov.loc["Vanilla", "recall_mean"] - ov.loc["B3", "recall_mean"]), 1),
        "PerteSel": num(100 * (ov.loc["Vanilla", "recall_mean"] - ov.loc[selected, "recall_mean"]), 1),
        "BunAuroc": num(ov.loc["B1", "auroc_mean"]), "BunFone": num(ov.loc["B1", "f1_mean"]),
        "AdaBNFone": num(ov.loc["B2-AdaBN+B3", "f1_mean"]), "AdaBNDelta": num(boot.loc["B2-AdaBN+B3", "delta_f1_vs_Vanilla"]),
        "MaxAurocDrop": num(q2.auroc_drop.max()), "MinAurocDrop": num(q2.auroc_drop.min()),
        "AuproVanShift": num(pix.loc[("vanilla", "shifted"), "au_pro_mean"]),
        "AuproVanClean": num(pix.loc[("vanilla", "clean"), "au_pro_mean"]),
        "AuproBunCoral": num(pix.loc[("b1_coral", "shifted"), "au_pro_mean"]),
        "AuproSel": num(pix.loc[(sel_variant, "shifted"), "au_pro_mean"]),
        "LatVan": num(costs.loc["vanilla", "latency_p50_ms"], 1), "LatVanP": num(costs.loc["vanilla", "latency_p95_ms"], 1),
        "FitVan": num(costs.loc["vanilla", "fit_seconds"], 0), "FitBun": num(costs.loc["b1", "fit_seconds"], 0),
        "ExchBtrois": num(ex.get(("B3", "intensité 3", "intensité 1"), np.nan), 2),
        "ExchBtroisOk": num(ex.get(("B3", "intensité 3", "même intensité"), np.nan), 2),
        "ExchSel": num(ex.get((selected, "intensité 3", "intensité 1"), np.nan), 2),
        "QRquatreBtrois": num(q4.loc[("B3", 20), "fpr_p90"], 2), "QRquatreSel": num(q4.loc[(selected, 20), "fpr_p90"], 2),
        "RhoLayerTwo": num(R["qr1"].set_index(["layer", "performance_drop"]).loc[("layer2", "f1_drop"), "spearman_rho"], 2),
        "RhoLayerTwoAuroc": num(R["qr1"].set_index(["layer", "performance_drop"]).loc[("layer2", "auroc_drop"), "spearman_rho"], 2),
        "NBlocs": str(int(boot.loc["Vanilla", "n_blocks"])),
    }
    W = worked_example(scores, alpha, seeds[0], "carpet" if "carpet" in scores.category.unique() else CATS[0],
                       "color_temperature_s1")
    rec, fpr = W["tp"] / max(1, W["tp"] + W["fn"]), W["fp"] / max(1, W["fp"] + W["tn"])
    f1 = 2 * W["tp"] / max(1, 2 * W["tp"] + W["fp"] + W["fn"])
    M.update({"ExN": str(W["n"]), "ExNp": str(W["n"] + 1), "ExK": str(W["k"]), "ExThr": num(W["thr"], 4),
              "ExCat": tex(W["category"]), "ExCond": tex(W["condition"]), "ExSeed": str(W["seed"]),
              "ExTP": str(W["tp"]), "ExFP": str(W["fp"]), "ExTN": str(W["tn"]), "ExFN": str(W["fn"]),
              "ExNdef": str(W["tp"] + W["fn"]), "ExNnorm": str(W["fp"] + W["tn"]), "ExRec": num(rec), "ExFPR": num(fpr),
              "ExFone": num(f1), "ExDeuxTP": str(2 * W["tp"]), "ExDenom": str(2 * W["tp"] + W["fp"] + W["fn"]),
              "ExLow": ", ".join(num(x) for x in W["low"]), "ExHigh": ", ".join(num(x) for x in W["high"])})
    (GEN / "macros.tex").write_text("".join(f"\\newcommand{{\\R{k}}}{{{v}}}\n" for k, v in M.items())
                                    + ("\\newif\\ifplusieursgraines\\plusieursgrainestrue\n" if multi else
                                       "\\newif\\ifplusieursgraines\\plusieursgrainesfalse\n"), encoding="utf-8")

    # --- tableaux
    # partitions
    rows = []
    for cn in CATS:
        p = args.splits / f"seed_{seeds[0]}" / f"{cn}.csv"
        if not p.exists():
            continue
        d = pd.read_csv(p)
        g = d.groupby("role")
        cell = lambda r: (f"{(d[(d.role == r)].label == 0).sum()} / {(d[(d.role == r)].label == 1).sum()}"
                          if r in ("validation", "test") else str((d.role == r).sum()))
        rows.append([cat(cn), cell("bank"), cell("adapt"), cell("calibration"), cell("validation"), cell("test")])
    table(GEN / "tab_partitions.tex", "lrrrrr", ["Catégorie", "Mémoire", "Adaptation", "Calibration",
                                                 "Validation (N / D)", "Test (N / D)"], rows)

    # sélection sur la validation
    sel = R["sel"].copy()
    rows = [[("\\textbf{" + tex(r.method) + "}") if r.method == selected else tex(r.method), num(r.f1), num(r.fpr),
             num(r.recall), "oui" if r.admissible else "non"] for _, r in sel.iterrows()]
    table(GEN / "tab_selection.tex", "lrrrc", ["Méthode (validation)", "F1", "FPR", "Rappel", "FPR $\\leq \\alpha$ + 0,05"], rows)

    # test principal avec IC
    b = R["boot"].set_index("method")
    rows = []
    for m in METHOD_ORDER:
        if m not in b.index:
            continue
        r = b.loc[m]
        name = "\\textbf{" + tex(m) + "}" if m == selected else tex(m)
        d = "--" if m == "Vanilla" else ci(r.delta_f1_vs_Vanilla, r.delta_f1_ci_low, r.delta_f1_ci_high)
        rows.append([name, ci(r.recall, r.recall_ci_low, r.recall_ci_high), ci(r.fpr, r.fpr_ci_low, r.fpr_ci_high),
                     ci(r.f1, r.f1_ci_low, r.f1_ci_high), d])
        if m in ("B3", "B2-Flat-field+B3", "B1+B2-CORAL+B3"):
            pass
    table(GEN / "tab_test_ic.tex", "lrrrr", ["Méthode", "Rappel", "FPR", "F1", "$\\Delta$F1 vs Vanilla"], rows)

    # métriques complémentaires
    rows = []
    for m in METHOD_ORDER:
        if m not in ov.index:
            continue
        r = ov.loc[m]
        sd = (lambda c: f" $\\pm$ {num(r[c + '_std'])}") if multi else (lambda c: "")
        rows.append(["\\textbf{" + tex(m) + "}" if m == selected else tex(m), num(r.auroc_mean) + sd("auroc"), num(r.ap_mean),
                     num(r.fpr_at_recall90_mean), num(r.calibration_gap_mean), num(r.missed_defects_mean, 1),
                     num(r.false_alarms_mean, 1)])
    table(GEN / "tab_complementaires.tex", "lrrrrrr", ["Méthode", "AUROC", "AP", "FPR à rappel 90\\,\\%", "FPR $-\\ \\alpha$",
                                                       "Manqués / bloc", "Fausses alertes / bloc"], rows)

    # par éclairage
    bs = R["by_shift"].query("role == 'test'").set_index(["method", "shift"])
    rows = []
    for s in SHIFT_ORDER:
        r = [SHIFT_FR[s]]
        for m in ("Vanilla", "B3", selected):
            x = bs.loc[(m, s)]
            r += [num(x.recall_mean), num(x.fpr_mean), num(x.f1_mean)]
        r.append(num(bs.loc[("Vanilla", s), "auroc_mean"]))
        r.append(num(bs.loc[(selected, s), "auroc_mean"]))
        rows.append(r)
    hdr = ["Éclairage", "\\multicolumn{3}{c}{Vanilla}", "\\multicolumn{3}{c}{B3}", f"\\multicolumn{{3}}{{c}}{{{tex(selected)}}}",
           "\\multicolumn{2}{c}{AUROC}"]
    sub = " & R & FPR & F1 & R & FPR & F1 & R & FPR & F1 & Van. & Ret. \\\\"
    table(GEN / "tab_par_eclairage.tex", "l" + "rrr" * 3 + "rr", hdr,
          ["\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\\cmidrule(lr){8-10}\\cmidrule(lr){11-12}" + sub, "\\midrule"]
          + [" & ".join(r) + " \\\\" for r in rows])

    # par catégorie
    bc = R["by_cat"].query("role == 'test'").set_index(["method", "category"])
    rows = []
    for cn in CATS:
        if ("Vanilla", cn) not in bc.index:
            continue
        r = [cat(cn)]
        for m in ("Vanilla", "B3", selected):
            x = bc.loc[(m, cn)]
            r += [num(x.recall_mean), num(x.fpr_mean), num(x.f1_mean)]
        r.append(num(bc.loc[("Vanilla", cn), "auroc_mean"]))
        best = max(("B2-Instance Norm", "B2-CORAL", "B2-AdaBN", "B2-Flat-field", "B1", "B1+B2-CORAL"),
                   key=lambda m: bc.loc[(m, cn), "auroc_mean"])
        r.append(f"{num(bc.loc[(best, cn), 'auroc_mean'])} {{\\footnotesize ({tex(best.replace('B2-', ''))})}}")
        rows.append(r)
    hdr = ["Catégorie", "\\multicolumn{3}{c}{Vanilla}", "\\multicolumn{3}{c}{B3}", f"\\multicolumn{{3}}{{c}}{{{tex(selected)}}}",
           "\\multicolumn{2}{c}{AUROC}"]
    sub = " & R & FPR & F1 & R & FPR & F1 & R & FPR & F1 & Van. & meilleure B1/B2 \\\\"
    table(GEN / "tab_par_categorie.tex", "l" + "rrr" * 3 + "rl", hdr,
          ["\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\\cmidrule(lr){8-10}\\cmidrule(lr){11-12}" + sub, "\\midrule"]
          + [" & ".join(r) + " \\\\" for r in rows])

    # ombrage : défauts manqués (types où B3 ou la méthode retenue manque au moins un défaut)
    sd = R["shade_def"]
    keep = sd[(sd.method.isin(["B3", selected])) & (sd.missed > 0)][["category", "defect_type"]].drop_duplicates()
    rows = []
    piv = sd.set_index(["method", "category", "defect_type"])
    for _, k in keep.sort_values(["category", "defect_type"]).iterrows():
        r = [cat(k.category), tex(k.defect_type)]
        for m in ("Vanilla", "B3", selected):
            if (m, k.category, k.defect_type) in piv.index:
                x = piv.loc[(m, k.category, k.defect_type)]
                r.append(f"{int(x.missed)}/{int(x.defects)}")
            else:
                r.append("--")
        rows.append(r)
    table(GEN / "tab_ombrage.tex", "llrrr", ["Catégorie", "Défaut", "Vanilla", "B3", tex(selected)], rows)
    R["shade_sev"]["recall"] = R["shade_sev"]["recall"].astype(float)

    # localisation
    rows = []
    for v in ["vanilla", "instance_norm", "adabn", "coral", "flatfield", "b1", "b1_coral"]:
        if (v, "shifted") not in pix.index:
            continue
        rows.append([tex(VARIANT_FR[v]), num(pix.loc[(v, "clean"), "au_pro_mean"]), num(pix.loc[(v, "shifted"), "au_pro_mean"]),
                     num(pix.loc[(v, "clean"), "pixel_auroc_mean"]), num(pix.loc[(v, "shifted"), "pixel_auroc_mean"])])
    table(GEN / "tab_localisation.tex", "lrrrr", ["Variante", "AU-PRO origine", "AU-PRO modifié", "AUROC pixel origine",
                                                  "AUROC pixel modifié"], rows)

    # coûts
    rows = []
    for v in ["vanilla", "instance_norm", "adabn", "coral", "flatfield", "b1", "b1_coral"]:
        r = costs.loc[v]
        rows.append([tex(VARIANT_FR[v]), num(r.bank_mb, 0), f"{r.bank_patches:,.0f}".replace(",", "\\,"), num(r.fit_seconds, 0),
                     num(r.latency_p50_ms, 1), num(r.latency_p95_ms, 1), num(r.adapt_seconds, 1), num(r.calibration_seconds, 1)])
    table(GEN / "tab_couts.tex", "lrrrrrrr", ["Variante", "Banque (Mo)", "Patchs", "Construction (s)", "p50 (ms)", "p95 (ms)",
                                              "Adaptation B2 (s)", "Calibration B3 (s)"], rows)

    # QR1
    rows = [[f"\\texttt{{{r.layer}}}", {"auroc_drop": "AUROC", "f1_drop": "F1 (limite d'origine)", "au_pro_drop": "AU-PRO"}[r.performance_drop],
             num(r.spearman_rho, 2), ("$<$ 0{,}001" if r.p_value < 1e-3 else num(r.p_value, 3)), str(int(r.n_blocks))]
            for _, r in R["qr1"].iterrows()]
    table(GEN / "tab_qr1.tex", "llrrr", ["Couche", "Baisse de", "$\\rho$ de Spearman", "p (indicative)", "Blocs"], rows)

    # échangeabilité
    rows = []
    for m in ("B3", selected):
        for t in ("intensité 2", "intensité 3"):
            rows.append([tex(m), t, num(ex.get((m, t, "même intensité"), np.nan), 3), num(ex.get((m, t, "intensité 1"), np.nan), 3)])
    table(GEN / "tab_echangeabilite.tex", "llrr", ["Méthode", "Testé sous", "FPR, limite recalibrée", "FPR, limite de l'intensité 1"], rows)

    # QR4
    rows = []
    for m in ("B3", selected):
        for n in sorted(R["qr4"].n.unique()):
            x = q4.loc[(m, n)]
            rows.append([tex(m), str(n), num(x.fpr_mean), num(x.fpr_p90), num(x.recall_mean), num(x.f1_mean), num(x.finite_share, 2)])
    table(GEN / "tab_qr4.tex", "lrrrrrr", ["Méthode", "n", "FPR moyen", "FPR 90\\textsuperscript{e} centile", "Rappel", "F1", "Seuils finis"], rows)

    # résultats défavorables
    neg = R["neg"]
    rows = [[cat(r.category), SHIFT_FR.get(r["shift"], r["shift"]), tex(r.versus), {"recall": "rappel", "f1": "F1"}[r.metric],
             num(r.selected), num(r.reference), num(r.delta), num(r.fpr_selected), num(r.fpr_reference)] for _, r in neg.iterrows()]
    if not rows:
        rows = [["\\multicolumn{9}{c}{aucun cas au-delà de 0,05}"]]
    table(GEN / "tab_defavorables.tex", "lllrrrrrr", ["Catégorie", "Éclairage", "Face à", "Mesure", "Retenue", "Référence",
                                                      "Écart", "FPR ret.", "FPR réf."], rows)

    # ablations
    a, abl_cats = ablation_tables(res)
    R["abl_cats_txt"] = ", ".join(tex(c) for c in abl_cats) if abl_cats else "aucune"
    M2 = {"AblCats": ", ".join(f"\\texttt{{{tex(c)}}}" for c in abl_cats) or "aucune", "AblNCats": str(len(abl_cats))}
    if a is not None:
        m = a[a.group == "modifié"]
        o = a[a.group == "origine"]

        def summ(df, keys):
            return df.groupby(keys, sort=False).agg(auroc=("auroc", "mean"), f1_b3=("f1_b3", "mean"), fpr_b3=("fpr_b3", "mean"),
                                                    patches=("bank_patches", "mean")).reset_index()
        # couches
        ms, os_ = summ(m[m.ablation == "layers"], ["setting"]), summ(o[o.ablation == "layers"], ["setting"]).set_index("setting")
        rows = [[f"\\texttt{{{tex(r.setting)}}}", num(os_.loc[r.setting, "auroc"]), num(r.auroc), num(r.f1_b3), num(r.fpr_b3),
                 f"{r.patches:,.0f}".replace(",", "\\,")] for _, r in ms.iterrows()]
        table(GEN / "tab_abl_couches.tex", "lrrrrr", ["Couches", "AUROC origine", "AUROC modifié", "F1 (B3)", "FPR (B3)", "Patchs"], rows)
        # coreset
        ms = summ(m[m.ablation == "coreset"], ["setting", "variant"])
        rows = [[tex(r.setting), tex(VARIANT_FR.get(r.variant, r.variant)), num(r.auroc), num(r.f1_b3), num(r.fpr_b3),
                 f"{r.patches:,.0f}".replace(",", "\\,")] for _, r in ms.iterrows()]
        table(GEN / "tab_abl_coreset.tex", "llrrrr", ["Coreset", "Variante", "AUROC modifié", "F1 (B3)", "FPR (B3)", "Patchs"], rows)
        # n pour B2
        ms = summ(m[m.ablation == "n_b2"], ["variant", "setting"])
        rows = [[tex(VARIANT_FR.get(r.variant, r.variant)), tex(r.setting), num(r.auroc), num(r.f1_b3), num(r.fpr_b3)] for _, r in ms.iterrows()]
        table(GEN / "tab_abl_nb2.tex", "llrrr", ["Variante", "Images cibles", "AUROC modifié", "F1 (B3)", "FPR (B3)"], rows)
        # B1 : une famille, et sans la famille testée, comparés à Vanilla et à B1 complet (coreset 10 %), famille par famille
        van = m[(m.ablation == "coreset") & (m.setting == "10 %") & (m.variant == "vanilla")].groupby("shift").auroc.mean()
        full = m[(m.ablation == "coreset") & (m.setting == "10 %") & (m.variant == "b1")].groupby("shift").auroc.mean()
        lofo = m[m.ablation == "b1_lofo"].copy()
        lofo["family"] = lofo.setting.str.replace("sans ", "", regex=False)
        lofo = lofo[lofo["shift"] == lofo["family"]].groupby("shift").auroc.mean()
        one = m[m.ablation == "b1_families"].copy()
        one = one[one["shift"] == one["setting"]].groupby("shift").auroc.mean()
        rows = []
        for s in SHIFT_ORDER:
            if s not in van.index:
                continue
            rows.append([SHIFT_FR[s], num(van.get(s)), num(full.get(s)), num(one.get(s, np.nan)), num(lofo.get(s, np.nan)),
                         num(full.get(s) - van.get(s)), num(lofo.get(s, np.nan) - van.get(s))])
        table(GEN / "tab_abl_bun.tex", "lrrrrrr", ["Famille testée", "Vanilla", "B1 (5 familles)", "B1 (cette famille seule)",
                                                   "B1 (sans cette famille)", "$\\Delta$ avec", "$\\Delta$ sans"], rows)
        if len(lofo):
            R["lofo_gap"] = (float(np.mean([full[s] - van[s] for s in lofo.index])), float(np.mean([lofo[s] - van[s] for s in lofo.index])))
        n_norm = (pd.read_csv(args.splits / f"seed_42" / f"{abl_cats[0]}.csv").query("role == 'validation' and label == 0").shape[0]
                  if (args.splits / "seed_42" / f"{abl_cats[0]}.csv").exists() else 0)
        M2["AblValNormales"] = str(n_norm)
    M2["NbHypConfirmees"] = "0"
    # hypothèses
    H = hypotheses(R)
    colour = {"confirmée": "\\textcolor{ok}{confirmée}", "réfutée": "\\textcolor{ko}{réfutée}",
              "réfutée en partie": "\\textcolor{ko}{réfutée en partie}", "non tranchée": "\\textcolor{gris}{non tranchée}"}
    rows = [[h, q, colour[v], e] for h, q, v, e in H]
    table(GEN / "tab_hypotheses.tex", "l>{\\raggedright\\arraybackslash}p{4.4cm}l>{\\raggedright\\arraybackslash}p{7.6cm}",
          ["", "Hypothèse (26/12/2026)", "Verdict", "Ce que disent les données"], rows)
    M2["NbHypConfirmees"] = str(sum(v == "confirmée" for _, _, v, _ in H))
    M2["NbHyp"] = str(len(H))
    with (GEN / "macros.tex").open("a", encoding="utf-8") as f:
        f.write("".join(f"\\newcommand{{\\R{k}}}{{{v}}}\n" for k, v in M2.items()))

    # --- figures
    fig_recall_fpr(R["boot"], selected, alpha)
    fig_fpr_by_shift(R["by_shift"], selected, alpha)
    fig_qr4(R["qr4"], selected, alpha)
    fig_exchangeability(R["exch"], selected, alpha)
    fig_qr2(R["qr2"])
    fig_shading(R["shade_sev"], selected)
    print(f"Rapport : graines {seeds}, méthode retenue {selected}, {len(H)} hypothèses, ablations : {abl_cats}")
    for h, q, v, e in H:
        print(f"  {h:4s} {v:18s} {e}")


if __name__ == "__main__":
    main()
