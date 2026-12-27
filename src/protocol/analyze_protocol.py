"""Analyse du protocole commun à partir des scores par image (results/protocol/scores.csv.gz).

Méthodes comparées (même modèle, mêmes images) :
    Vanilla            PatchCore, seuil conforme calculé sur la CALIBRATION sous éclairage d'origine
    B3                 PatchCore, seuil conforme recalculé sur la CALIBRATION sous l'éclairage évalué
    B2-<v>             variante B2 adaptée, seuil source (calibration sous éclairage d'origine)
    B2-<v>+B3          variante B2 adaptée, seuil conforme sous l'éclairage évalué
    B1, B1+B3          banque invariante (budget égal), seuil source / seuil conforme sous l'éclairage évalué
    B1+B2-CORAL(+B3)   banque B1 puis alignement CORAL
    Oracle (diagnostic) meilleur F1 possible en choisissant le seuil SUR le test : borne, jamais utilisable

La méthode finale est choisie sur la VALIDATION avec la règle fixée dans configs/protocol.yaml,
puis rapportée une seule fois sur le TEST.

    python -m src.protocol.analyze_protocol [--results results/protocol]
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from src.protocol.config import REPO_ROOT, load_config
from src.protocol.conformal import conformal_rank, conformal_threshold, min_calibration_size
from src.protocol.metrics import auroc, average_precision, confusion, fpr_at_recall, oracle_f1

BLOCK = ["seed", "category", "condition", "shift", "severity"]
METHOD_BASE = {"instance_norm": "B2-Instance Norm", "adabn": "B2-AdaBN", "coral": "B2-CORAL", "flatfield": "B2-Flat-field",
               "b1": "B1", "b1_coral": "B1+B2-CORAL", "dua": "B2-DUA", "stfpm": "STFPM"}
METRICS = ("recall", "fpr", "f1", "auroc", "ap", "fpr_at_recall90", "calibration_gap")


def method_specs(variants: list[str]) -> list[dict]:
    specs = [{"method": "Vanilla", "variant": "vanilla", "threshold": "source"},
             {"method": "B3", "variant": "vanilla", "threshold": "target"}]
    for v in variants:
        base = METHOD_BASE.get(v, v)
        specs.append({"method": base, "variant": v, "threshold": "source"})
        specs.append({"method": f"{base}+B3", "variant": v, "threshold": "target"})
    return specs


def evaluated_variants(run_cfg: dict, present) -> list[str]:
    wanted = list(run_cfg["b2"]["variants"]) + list(run_cfg.get("b1", {}).get("variants", []))
    return [v for v in wanted if v in set(present)]


# ===================================================================== décisions par bloc
def compute_decisions(scores: pd.DataFrame, alpha: float, variants: list[str]):
    """-> (métriques par bloc et par méthode, décisions par image)."""
    cal = scores[scores.role == "calibration"]
    src = (cal[(cal.state == "source")].groupby(["seed", "category", "variant"]).score.apply(np.asarray))
    tgt = (cal[(cal.state == "adapted")].groupby(BLOCK + ["variant"]).score.apply(np.asarray))
    ev = scores[scores.role.isin(["validation", "test"]) & (scores.state == "adapted")]

    block_rows, image_rows = [], []
    for spec in method_specs(variants):
        sub = ev[ev.variant == spec["variant"]]
        for key, g in sub.groupby(BLOCK + ["role"]):
            seed, cat, cond, shift, sev, role = key
            cal_scores = src[(seed, cat, spec["variant"])] if spec["threshold"] == "source" else tgt[(seed, cat, cond, shift, sev, spec["variant"])]
            thr = conformal_threshold(cal_scores, alpha)
            y, s = g.label.to_numpy(), g.score.to_numpy()
            c = confusion(y, s, thr)
            block_rows.append({"method": spec["method"], "variant": spec["variant"], "threshold_type": spec["threshold"],
                               "seed": seed, "category": cat, "condition": cond, "shift": shift, "severity": sev,
                               "role": role, "threshold": thr, "n_calibration": len(cal_scores),
                               "threshold_finite": math.isfinite(thr), "auroc": auroc(y, s),
                               "ap": average_precision(y, s), "fpr_at_recall90": fpr_at_recall(y, s, 0.9),
                               "calibration_gap": c.fpr - alpha, **c.as_dict()})
            image_rows.append(pd.DataFrame({"method": spec["method"], "seed": seed, "category": cat, "condition": cond,
                                            "role": role, "image_id": g.image_id.to_numpy(), "defect_type": g.defect_type.to_numpy(),
                                            "label": y, "score": s, "threshold": thr, "predicted_defect": (s > thr).astype(int)}))
    # Oracle de diagnostic (Vanilla, seuil choisi sur les données évaluées)
    for key, g in ev[ev.variant == "vanilla"].groupby(BLOCK + ["role"]):
        seed, cat, cond, shift, sev, role = key
        block_rows.append({"method": "Oracle (diagnostic)", "variant": "vanilla", "threshold_type": "oracle",
                           "seed": seed, "category": cat, "condition": cond, "shift": shift, "severity": sev, "role": role,
                           "f1": oracle_f1(g.label, g.score), "auroc": auroc(g.label, g.score),
                           "ap": average_precision(g.label, g.score)})
    return pd.DataFrame(block_rows), pd.concat(image_rows, ignore_index=True)


# ===================================================================== agrégats et intervalles
def summarize(blocks: pd.DataFrame, by: list[str], metrics=METRICS) -> pd.DataFrame:
    """Moyenne sur les blocs pour chaque graine, puis moyenne ± écart-type entre graines."""
    per_seed = blocks.groupby(by + ["seed"])[list(metrics) + ["fn", "fp"]].mean().reset_index()
    agg = per_seed.groupby(by).agg(**{f"{m}_mean": (m, "mean") for m in metrics},
                                   **{f"{m}_std": (m, "std") for m in metrics},
                                   missed_defects_mean=("fn", "mean"), false_alarms_mean=("fp", "mean"),
                                   n_seeds=("seed", "nunique")).reset_index()
    return agg


def bootstrap_methods(images: pd.DataFrame, methods: list[str], role: str, n_boot: int, confidence: float,
                      reference: str | None = None, seed: int = 0) -> pd.DataFrame:
    """Intervalles bootstrap appariés (rééchantillonnage des images dans chaque bloc, normales et défauts
    séparément ; seuils fixés). Statistique = moyenne sur les blocs du rappel, du FPR et du F1."""
    rng = np.random.default_rng(seed)
    d = images[(images.role == role) & images.method.isin(methods)]
    blocks = list(d.groupby(["seed", "category", "condition"]))
    sums = {m: {k: np.zeros(n_boot) for k in ("recall", "fpr", "f1")} for m in methods}
    obs = {m: {k: 0.0 for k in ("recall", "fpr", "f1")} for m in methods}
    nb = 0
    for _, g in blocks:
        piv = g.pivot_table(index="image_id", columns="method", values="predicted_defect", aggfunc="first")
        if piv.shape[1] != len(methods):
            continue
        labels = g.drop_duplicates("image_id").set_index("image_id").label.reindex(piv.index).to_numpy().astype(bool)
        preds = piv[methods].to_numpy().T.astype(bool)                      # (méthodes, images)
        idx = np.concatenate([rng.choice(np.flatnonzero(labels == c), size=(n_boot, (labels == c).sum()))
                              for c in (False, True) if (labels == c).any()], axis=1)
        yl = labels[idx]                                                    # (n_boot, n)
        for mi, m in enumerate(methods):
            p = preds[mi][idx]
            tp, fp = (p & yl).sum(1), (p & ~yl).sum(1)
            fn, tn = (~p & yl).sum(1), (~p & ~yl).sum(1)
            with np.errstate(invalid="ignore", divide="ignore"):
                sums[m]["recall"] += tp / (tp + fn)
                sums[m]["fpr"] += fp / (fp + tn)
                sums[m]["f1"] += np.where(2 * tp + fp + fn > 0, 2 * tp / (2 * tp + fp + fn), np.nan)
            c = confusion(labels, preds[mi].astype(float), 0.5)
            obs[m]["recall"] += c.recall
            obs[m]["fpr"] += c.fpr
            obs[m]["f1"] += c.f1
        nb += 1
    lo_q, hi_q = (1 - confidence) / 2 * 100, (1 + confidence) / 2 * 100
    rows = []
    for m in methods:
        row = {"method": m, "role": role, "n_blocks": nb}
        for k in ("recall", "fpr", "f1"):
            dist = sums[m][k] / nb
            row[k] = obs[m][k] / nb
            row[f"{k}_ci_low"], row[f"{k}_ci_high"] = np.nanpercentile(dist, [lo_q, hi_q])
            if reference and m != reference:
                diff = dist - sums[reference][k] / nb
                row[f"delta_{k}_vs_{reference}"] = row[k] - obs[reference][k] / nb
                row[f"delta_{k}_ci_low"], row[f"delta_{k}_ci_high"] = np.nanpercentile(diff, [lo_q, hi_q])
        rows.append(row)
    return pd.DataFrame(rows)


def select_on_validation(blocks: pd.DataFrame, alpha: float, margin: float) -> tuple[str, pd.DataFrame]:
    """Règle fixée avant le test : F1 moyen maximal parmi les méthodes de FPR moyen <= alpha + marge,
    sur la VALIDATION et sous éclairage modifié uniquement."""
    v = blocks[(blocks.role == "validation") & (blocks.condition != "clean") & (blocks.method != "Oracle (diagnostic)")]
    table = v.groupby("method")[["f1", "fpr", "recall"]].mean().sort_values("f1", ascending=False).reset_index()
    table["admissible"] = table.fpr <= alpha + margin
    pool = table[table.admissible] if table.admissible.any() else table
    return str(pool.iloc[0].method), table


def n_curve(scores: pd.DataFrame, variant: str, method: str, alpha: float, ns: list[int], draws: int, seed: int = 0) -> pd.DataFrame:
    """QR4 : effet du nombre n d'images de calibration sur le seuil B3 (tirages sans remise)."""
    rng = np.random.default_rng(seed)
    cal = scores[(scores.role == "calibration") & (scores.state == "adapted") & (scores.variant == variant) & (scores.condition != "clean")]
    test = scores[(scores.role == "test") & (scores.state == "adapted") & (scores.variant == variant) & (scores.condition != "clean")]
    cal_g = cal.groupby(["seed", "category", "condition"]).score.apply(np.asarray)
    src = (scores[(scores.role == "calibration") & (scores.state == "source") & (scores.variant == variant)]
           .groupby(["seed", "category"]).score.apply(np.asarray))
    rows = []
    for key, g in test.groupby(["seed", "category", "condition"]):
        pool = cal_g[key]
        y, s = g.label.to_numpy(), g.score.to_numpy()
        for n in ns:
            if n == 0:   # aucune image du nouvel éclairage : limite d'origine (calibration sous l'éclairage d'origine)
                thr = conformal_threshold(src[key[:2]], alpha)
                c = confusion(y, s, thr)
                rows.append({"method": method, "n": 0, "category": key[1], "threshold_finite": math.isfinite(thr),
                             "fpr": c.fpr, "recall": c.recall, "f1": c.f1})
                continue
            if n > len(pool):
                continue
            for _ in range(draws):
                thr = conformal_threshold(rng.choice(pool, size=n, replace=False), alpha)
                c = confusion(y, s, thr)
                rows.append({"method": method, "n": n, "category": key[1], "threshold_finite": math.isfinite(thr),
                             "fpr": c.fpr, "recall": c.recall, "f1": c.f1})
    d = pd.DataFrame(rows)
    if d.empty:
        return d
    return d.groupby(["method", "n"]).agg(fpr_mean=("fpr", "mean"), fpr_p90=("fpr", lambda x: np.quantile(x, 0.9)),
                                          recall_mean=("recall", "mean"), f1_mean=("f1", "mean"),
                                          finite_share=("threshold_finite", "mean"), draws=("fpr", "size"),
                                          n_categories=("category", "nunique")).reset_index()


# ===================================================================== tests appariés
def paired_tests(blocks: pd.DataFrame, pairs: list[tuple[str, str, str]], role: str = "test") -> pd.DataFrame:
    """Test de Wilcoxon apparié (signé, bilatéral) sur les blocs graine × catégorie × éclairage modifié : pour chaque
    paire (A, B, mesure), les écarts A − B bloc par bloc. Correction de Holm sur l'ensemble des tests."""
    from scipy.stats import wilcoxon
    b = blocks[(blocks.role == role) & (blocks.condition != "clean")]
    rows = []
    for a, ref, metric in pairs:
        pa = b[b.method == a].set_index(["seed", "category", "condition"])[metric]
        pr = b[b.method == ref].set_index(["seed", "category", "condition"])[metric]
        d = (pa - pr).dropna()
        if len(d) < 6 or (d == 0).all():
            continue
        stat = wilcoxon(d.to_numpy(), zero_method="wilcox", alternative="two-sided")
        rows.append({"method": a, "versus": ref, "metric": metric, "n_blocks": int(len(d)), "mean_diff": float(d.mean()),
                     "median_diff": float(d.median()), "share_better": float((d > 0).mean()), "p_value": float(stat.pvalue)})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    order = np.argsort(out.p_value.to_numpy())
    m, adj, running = len(out), np.empty(len(out)), 0.0
    for rank, i in enumerate(order):                       # Holm : p_(k) × (m − k), rendu monotone
        running = max(running, min(1.0, out.p_value.iloc[i] * (m - rank)))
        adj[i] = running
    out["p_holm"] = adj
    return out


# ===================================================================== QR6 : anomalies logiques
LOGICAL_DEFECTS = {("metal_nut", "flip"): "écrou retourné", ("transistor", "misplaced"): "transistor déplacé ou absent"}


def recall_by_defect(images: pd.DataFrame, methods: list[str]) -> pd.DataFrame:
    """Rappel par type de défaut (test), sous l'éclairage d'origine et sous les éclairages modifiés, avec la marque
    « logique » pour les anomalies où la pièce est intacte mais mal placée ou retournée (QR6)."""
    d = images[(images.role == "test") & (images.label == 1) & images.method.isin(methods)]
    d = d.assign(lighting=np.where(d.condition == "clean", "origine", "modifié"))
    r = (d.groupby(["category", "defect_type", "method", "lighting"]).predicted_defect.mean()
         .rename("recall").reset_index())
    r["logical"] = [(c, t) in LOGICAL_DEFECTS for c, t in zip(r.category, r.defect_type)]
    return r


def worked_example(scores: pd.DataFrame, images: pd.DataFrame, alpha: float, seed, category, condition) -> str:
    """Recalcul complet d'un exemple (seuil, TP, FP, TN, FN, rappel, F1), comme demandé par le prof."""
    cal = scores[(scores.role == "calibration") & (scores.state == "adapted") & (scores.variant == "vanilla") &
                 (scores.seed == seed) & (scores.category == category) & (scores.condition == condition)].score.sort_values().to_numpy()
    n = len(cal)
    k = conformal_rank(n, alpha)
    thr = conformal_threshold(cal, alpha)
    g = images[(images.method == "B3") & (images.role == "test") & (images.seed == seed) &
               (images.category == category) & (images.condition == condition)]
    c = confusion(g.label, g.score, thr)
    lines = [f"Exemple recalculé : B3, graine {seed}, {category}, {condition}, alpha = {alpha}", "",
             f"- {n} scores de calibration (images normales, éclairage {condition}), triés : "
             f"{', '.join(f'{x:.3f}' for x in cal[:5])} … {', '.join(f'{x:.3f}' for x in cal[-3:])}",
             f"- k = ⌈(n+1)(1−α)⌉ = ⌈{n + 1} × {1 - alpha:.2f}⌉ = {k} → seuil = {k}ᵉ plus petit score = {thr:.4f}",
             f"- Test : {c.n_normal} normales, {c.n_defect} défauts ; décision « défaut » si score > seuil",
             f"- TP = {c.tp}, FP = {c.fp}, TN = {c.tn}, FN = {c.fn}",
             f"- Rappel = TP / (TP + FN) = {c.tp}/{c.n_defect} = {c.recall:.3f}",
             f"- FPR = FP / (FP + TN) = {c.fp}/{c.n_normal} = {c.fpr:.3f}",
             f"- F1 = 2TP / (2TP + FP + FN) = {2 * c.tp}/{2 * c.tp + c.fp + c.fn} = {c.f1:.3f}"]
    return "\n".join(lines)


def by_cat_shift(shifted_blocks: pd.DataFrame) -> pd.DataFrame:
    return summarize(shifted_blocks, ["method", "role", "category", "shift"])


def qr1_correlation(results_dir: Path, blocks: pd.DataFrame, pix: pd.DataFrame) -> pd.DataFrame:
    """QR1 : corrélation de Spearman entre la dérive des statistiques de canal (par couche) et la baisse de
    performance de Vanilla (AUROC, F1 au seuil source, AU-PRO) par rapport à l'éclairage d'origine."""
    from scipy.stats import spearmanr
    path = results_dir / "feature_drift.csv"
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    drift = pd.read_csv(path)
    if drift.empty:
        return pd.DataFrame()
    key = ["seed", "category", "condition"]
    v = blocks[(blocks.method == "Vanilla") & (blocks.role == "test")][key + ["auroc", "f1"]]
    p = pix[(pix.variant == "vanilla") & (pix.role == "test")][key + ["au_pro"]]
    perf = v.merge(p, on=key, how="left")
    ref = perf[perf.condition == "clean"].set_index(["seed", "category"])
    perf = perf[perf.condition != "clean"].copy()
    for m in ("auroc", "f1", "au_pro"):
        perf[f"{m}_drop"] = ref[m].reindex(pd.MultiIndex.from_frame(perf[["seed", "category"]])).to_numpy() - perf[m].to_numpy()
    d = drift[drift.condition != "clean"].merge(perf, on=key)
    rows = []
    for layer, g in d.groupby("layer"):
        for m in ("auroc_drop", "f1_drop", "au_pro_drop"):
            ok = g[["drift", m]].dropna()
            if len(ok) >= 3 and ok["drift"].nunique() > 1 and ok[m].nunique() > 1:
                rho, pval = spearmanr(ok["drift"], ok[m])
            else:
                rho, pval = float("nan"), float("nan")
            rows.append({"layer": layer, "performance_drop": m, "spearman_rho": rho, "p_value": pval, "n_blocks": len(ok),
                         "drift_mean": float(g.drift.mean())})
    return pd.DataFrame(rows)


def qr2_table(by_shift: pd.DataFrame, clean: pd.DataFrame) -> pd.DataFrame:
    """QR2 : ranking (AUROC, indépendante du seuil) contre calibration (F1 au seuil source, B3, oracle)."""
    t = by_shift[by_shift.role == "test"]
    c = clean[clean.role == "test"].set_index("method")
    rows = []
    for shift, g in t.groupby("shift"):
        g = g.set_index("method")
        get = lambda m, k: float(g.loc[m, k]) if m in g.index else float("nan")
        rows.append({"shift": shift,
                     "auroc_clean": float(c.loc["Vanilla", "auroc_mean"]) if "Vanilla" in c.index else float("nan"),
                     "auroc_shifted": get("Vanilla", "auroc_mean"),
                     "f1_source_threshold": get("Vanilla", "f1_mean"), "f1_b3": get("B3", "f1_mean"),
                     "f1_oracle": get("Oracle (diagnostic)", "f1_mean")})
    d = pd.DataFrame(rows)
    if not d.empty:
        d["auroc_drop"] = d.auroc_clean - d.auroc_shifted
        d["f1_gap_source_vs_oracle"] = d.f1_oracle - d.f1_source_threshold
    return d


def exchangeability(scores: pd.DataFrame, alpha: float, methods: list[tuple[str, str]]) -> pd.DataFrame:
    """Limite de la garantie de B3 : seuil calibré sous l'intensité 1 d'une famille d'éclairage, appliqué
    quand l'éclairage continue de dériver (intensités 2 et 3), comparé au seuil calibré sur place."""
    cal = scores[(scores.role == "calibration") & (scores.state == "adapted")]
    test = scores[(scores.role == "test") & (scores.state == "adapted")]
    rows = []
    for method, variant in methods:
        c = cal[cal.variant == variant].groupby(["seed", "category", "shift", "severity"]).score.apply(np.asarray)
        t = test[test.variant == variant]
        for (seed, cat, shift, sev), g in t[t.severity > 1].groupby(["seed", "category", "shift", "severity"]):
            if (seed, cat, shift, 1) not in c.index:
                continue
            y, s = g.label.to_numpy(), g.score.to_numpy()
            for calibrated_on, pool in (("intensité 1", c[(seed, cat, shift, 1)]), ("même intensité", c[(seed, cat, shift, sev)])):
                cf = confusion(y, s, conformal_threshold(pool, alpha))
                rows.append({"method": method, "seed": seed, "category": cat, "shift": shift, "tested_on": f"intensité {sev}",
                             "calibrated_on": calibrated_on, "fpr": cf.fpr, "recall": cf.recall, "f1": cf.f1})
    return pd.DataFrame(rows)


def negative_results(cat_shift: pd.DataFrame, selected: str, tol: float = 0.05) -> pd.DataFrame:
    """Cas (catégorie, éclairage) du test où la méthode retenue fait moins bien que Vanilla ou B3 de plus de
    `tol` en rappel ou en F1 : ils sont listés dans le rapport, pas cachés."""
    t = cat_shift[cat_shift.role == "test"]
    sel = t[t.method == selected].set_index(["category", "shift"])
    rows = []
    # Face à Vanilla, seul le F1 est comparé : Vanilla signale presque tout sous un nouvel éclairage, son rappel
    # élevé s'accompagne d'un FPR élevé. Face à B3 (même niveau de fausses alertes visé), rappel et F1.
    for ref, metrics in (("Vanilla", ("f1_mean",)), ("B3", ("recall_mean", "f1_mean"))):
        if ref == selected:
            continue
        r = t[t.method == ref].set_index(["category", "shift"])
        for key in sel.index.intersection(r.index):
            for m in metrics:
                delta = float(sel.loc[key, m] - r.loc[key, m])
                if delta < -tol:
                    rows.append({"category": key[0], "shift": key[1], "versus": ref, "metric": m.removesuffix("_mean"),
                                 "selected": float(sel.loc[key, m]), "reference": float(r.loc[key, m]), "delta": delta,
                                 "fpr_selected": float(sel.loc[key, "fpr_mean"]), "fpr_reference": float(r.loc[key, "fpr_mean"])})
    return pd.DataFrame(rows, columns=["category", "shift", "versus", "metric", "selected", "reference", "delta",
                                       "fpr_selected", "fpr_reference"])


def qr6_shifts(qr6_dir: Path, alpha: float) -> pd.DataFrame | None:
    """QR6 (2/2) : flou et perspective, calculés à part (results/protocol_qr6, graine 42) puis analysés par ce même
    script. Renvoie le test sous ces décalages et sous l'éclairage d'origine, ou None s'ils ne sont pas encore calculés."""
    f = qr6_dir / "summary" / "summary_by_shift.csv"
    if not f.exists():
        return None
    by = pd.read_csv(f)
    clean = pd.read_csv(qr6_dir / "summary" / "summary_clean.csv")
    by = by[by.role == "test"]
    clean = clean[clean.role == "test"].assign(shift="origine")
    out = pd.concat([clean, by], ignore_index=True)[["method", "shift", "recall_mean", "fpr_mean", "f1_mean", "auroc_mean"]]
    order_m = {m: i for i, m in enumerate(["Vanilla", "B3", "B2-Instance Norm", "B2-Instance Norm+B3"])}
    out = out[out.method.isin(order_m)]
    order_s = {"origine": 0, "blur": 1, "perspective": 2}
    return out.sort_values(["shift", "method"], key=lambda c: c.map(order_s if c.name == "shift" else order_m)).reset_index(drop=True)


def h9_verdict(defects: pd.DataFrame, method: str, margin: float = 0.05) -> tuple[pd.DataFrame, str]:
    """H9 : sous éclairage modifié, l'anomalie logique est-elle détectée moins bien (d'au moins `margin`) que les
    autres défauts de la même catégorie ?"""
    d = defects[(defects.method == method) & (defects.lighting == "modifié")]
    rows = []
    for (cat, t), name in LOGICAL_DEFECTS.items():
        g = d[d.category == cat]
        if g.empty or not (g.defect_type == t).any():
            continue
        logical = float(g[g.defect_type == t].recall.iloc[0])
        others = float(g[g.defect_type != t].recall.mean())
        rows.append({"category": cat, "defect_type": t, "recall_logical": logical, "recall_others_mean": others,
                     "gap": others - logical, "lower_by_margin": others - logical >= margin})
    v = pd.DataFrame(rows)
    if v.empty:
        return v, "non évaluable (catégories absentes)"
    ok = bool(v.lower_by_margin.all())
    return v, ("confirmée" if ok else "réfutée") + f" (critère : rappel plus bas d'au moins {margin:.2f} dans les deux catégories)"


def h8_verdict(qr6_dir: Path, margin: float = 0.005) -> tuple[pd.DataFrame, str] | None:
    """H8 : à l'intensité 3, B2-Instance Norm gagne-t-il plus de `margin` d'AUROC sur Vanilla sous flou ET perspective ?"""
    f = qr6_dir / "summary" / "summary_by_shift_severity.csv"
    if not f.exists():
        return None
    d = pd.read_csv(f)
    d = d[(d.role == "test") & (d.severity == 3)]
    rows = []
    for sh in ("blur", "perspective"):
        g = d[d["shift"] == sh].set_index("method")
        if not {"Vanilla", "B2-Instance Norm"} <= set(g.index):
            continue
        rows.append({"shift": sh, "auroc_vanilla": g.loc["Vanilla", "auroc_mean"],
                     "auroc_instance_norm": g.loc["B2-Instance Norm", "auroc_mean"],
                     "auroc_gain": g.loc["B2-Instance Norm", "auroc_mean"] - g.loc["Vanilla", "auroc_mean"],
                     "fpr_vanilla": g.loc["Vanilla", "fpr_mean"], "fpr_b3": g.loc["B3", "fpr_mean"] if "B3" in g.index else np.nan})
    v = pd.DataFrame(rows)
    if len(v) < 2:
        return v, "non évaluable"
    refuted = bool((v.auroc_gain > margin).all())
    return v, ("réfutée" if refuted else "non réfutée") + f" (critère de réfutation : gain d'AUROC > +{margin} sous les deux décalages)"


def qr3_table(overall: pd.DataFrame, costs: pd.DataFrame, alpha: float) -> pd.DataFrame:
    """QR3 : effet de chaque brique SEULE face à Vanilla, sur les deux problèmes du sujet. Classement : écart d'AUROC
    (indépendant du seuil). Calibration : écart du FPR à la limite de la méthode, et écart à α. Plus son coût."""
    t = overall[overall.role == "test"].set_index("method")
    if "Vanilla" not in t.index:
        return pd.DataFrame()
    v = t.loc["Vanilla"]
    name_of = {"vanilla": "Vanilla", **METHOD_BASE}
    c = costs.assign(method=costs.variant.map(name_of)).set_index("method") if not costs.empty else pd.DataFrame()
    rows = []
    for m, brick in [("B3", "B3 : limite conforme"), ("B2-Instance Norm", "B2 (b) : Instance Norm"),
                     ("B2-AdaBN", "B2 (a) : AdaBN"), ("B2-CORAL", "B2 (c) : CORAL"), ("B2-Flat-field", "B2 : Flat-field (exploratoire)"),
                     ("B1", "B1 : banque invariante")]:
        if m not in t.index:
            continue
        r = t.loc[m]
        base = "Vanilla" if m == "B3" else m
        rows.append({"brick": brick, "method": m, "d_auroc": r.auroc_mean - v.auroc_mean, "d_fpr": r.fpr_mean - v.fpr_mean,
                     "fpr_minus_alpha": r.fpr_mean - alpha, "d_recall": r.recall_mean - v.recall_mean,
                     "bank_patches": c.loc[base, "bank_patches"] if base in c.index else np.nan,
                     "fit_seconds": c.loc[base, "fit_seconds"] if base in c.index else np.nan})
    return pd.DataFrame(rows)


def extra_categories(extra_dir: Path, method: str) -> dict | None:
    """Extension à d'autres catégories (results/protocol_extra, méthode figée) : tableaux et verdict H10."""
    f = extra_dir / "summary" / "summary_overall.csv"
    if not f.exists():
        return None
    ss = extra_dir / "summary" / "study_summary.json"
    if ss.exists():                       # la méthode figée lors de l'analyse de l'extension
        method = json.loads(ss.read_text(encoding="utf-8")).get("selected_method", method)
    ov = pd.read_csv(f)
    ov = ov[ov.role == "test"].set_index("method")
    cat = pd.read_csv(extra_dir / "summary" / "summary_by_category.csv")
    cat = cat[cat.role == "test"]
    keep = [m for m in ["Vanilla", "B3", "B2-Instance Norm", method] if m in ov.index]
    boot = extra_dir / "summary" / "bootstrap_test_selected_vs_b3.csv"
    b = pd.read_csv(boot) if boot.exists() else pd.DataFrame()
    b = b[b.method == method] if not b.empty else b
    ok = (method in ov.index and "B3" in ov.index and "Vanilla" in ov.index
          and ov.loc[method, "f1_mean"] >= ov.loc["B3", "f1_mean"] and ov.loc[method, "f1_mean"] > ov.loc["Vanilla", "f1_mean"]
          and ov.loc[method, "fpr_mean"] < ov.loc["B3", "fpr_mean"])
    return {"overall": ov.loc[keep].reset_index(), "by_category": cat[cat.method.isin(keep)],
            "boot_vs_b3": b, "categories": sorted(cat.category.unique()),
            "verdict": "non réfutée" if ok else "réfutée", "method": method}


def _json_safe(x):
    """JSON strict : NaN / infini -> null, types numpy -> types Python."""
    if isinstance(x, dict):
        return {k: _json_safe(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_json_safe(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if math.isfinite(x) else None
    if isinstance(x, np.bool_):
        return bool(x)
    return x


# ===================================================================== rapport
def _fmt(x, d=3):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}f}"


def _ci(row, k):
    return f"{_fmt(row[k])} [{_fmt(row[f'{k}_ci_low'])} ; {_fmt(row[f'{k}_ci_high'])}]"


def _md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    out += ["| " + " | ".join(str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(out)


def analyze(results_dir: Path, cfg: dict, fixed_method: str | None = None) -> dict:
    out = results_dir / "summary"
    out.mkdir(parents=True, exist_ok=True)
    scores = pd.read_csv(results_dir / "scores.csv.gz")
    info = json.loads((results_dir / "run_info.json").read_text(encoding="utf-8"))
    run_cfg = info.get("config", cfg)
    alpha = cfg["decision"]["alpha"]
    variants = evaluated_variants(run_cfg, scores.variant.unique())
    st = cfg["statistics"]

    blocks, images = compute_decisions(scores, alpha, variants)
    blocks.to_csv(out / "metrics_by_block.csv", index=False)
    images.to_csv(out / "decisions_by_image.csv.gz", index=False)

    shifted = blocks[blocks.condition != "clean"]
    overall = summarize(shifted, ["method", "role"])
    by_shift = summarize(shifted, ["method", "role", "shift"])
    by_sev = summarize(shifted, ["method", "role", "shift", "severity"])
    by_cat = summarize(shifted, ["method", "role", "category"])
    clean = summarize(blocks[blocks.condition == "clean"], ["method", "role"])
    for name, df in [("overall", overall), ("by_shift", by_shift), ("by_shift_severity", by_sev),
                     ("by_category", by_cat), ("clean", clean)]:
        df.to_csv(out / f"summary_{name}.csv", index=False)

    selected, sel_table = select_on_validation(blocks, alpha, cfg["decision"].get("selection_fpr_margin", 0.05))
    if fixed_method:                       # méthode figée à l'avance (ex. extension à d'autres catégories)
        if fixed_method not in set(blocks.method):
            raise SystemExit(f"Méthode figée inconnue dans ces résultats : {fixed_method}")
        selected = fixed_method
    sel_table.to_csv(out / "selection_validation.csv", index=False)

    core = [sp["method"] for sp in method_specs(variants)]
    shifted_imgs = images[images.condition != "clean"]
    boot_test = bootstrap_methods(shifted_imgs, core, "test", st["bootstrap"], st["confidence"], reference="Vanilla")
    boot_b3 = bootstrap_methods(shifted_imgs, ["B3", selected] if selected != "B3" else ["B3"], "test",
                                st["bootstrap"], st["confidence"], reference="B3")
    boot_test.to_csv(out / "bootstrap_test_vs_vanilla.csv", index=False)
    boot_b3.to_csv(out / "bootstrap_test_selected_vs_b3.csv", index=False)

    # Ombrage : défauts manqués par type de défaut
    sh = images[(images.condition.str.startswith("shading")) & (images.role == "test") & (images.label == 1)]
    shading = (sh.groupby(["method", "category", "defect_type"]).agg(defects=("label", "size"),
                                                                       missed=("predicted_defect", lambda p: int((p == 0).sum())))
               .reset_index())
    shading["recall"] = 1 - shading.missed / shading.defects
    shading.to_csv(out / "shading_missed_by_defect.csv", index=False)
    shading_sev = (sh.assign(severity=sh.condition.str.extract(r"_s(\d)$", expand=False).astype(int))
                   .groupby(["method", "severity"]).agg(defects=("label", "size"),
                                                          missed=("predicted_defect", lambda p: int((p == 0).sum())))
                   .reset_index())
    shading_sev["recall"] = 1 - shading_sev.missed / shading_sev.defects
    shading_sev.to_csv(out / "shading_missed_by_severity.csv", index=False)

    # QR4
    sel_variant = blocks[blocks.method == selected].variant.iloc[0]
    curves = [n_curve(scores, "vanilla", "B3", alpha, cfg["decision"]["n_curve"], cfg["decision"]["n_curve_draws"])]
    if selected != "B3":
        curves.append(n_curve(scores, sel_variant, selected, alpha, cfg["decision"]["n_curve"], cfg["decision"]["n_curve_draws"]))
    qr4 = pd.concat(curves, ignore_index=True)
    qr4.to_csv(out / "qr4_calibration_size.csv", index=False)

    # Tests appariés (Wilcoxon, Holm) sur les blocs du test sous éclairage modifié
    sel_base = selected.removesuffix("+B3")
    pairs = [(selected, "Vanilla", "f1"), (selected, "B3", "f1"), ("B3", "Vanilla", "f1"), ("B3", "Vanilla", "fpr"),
             (selected, "B3", "fpr"), (selected, sel_base, "f1"), (sel_base, "Vanilla", "auroc"), ("B1", "Vanilla", "auroc")]
    present = set(blocks.method)
    ptests = paired_tests(blocks, [p for p in pairs if p[0] in present and p[1] in present and p[0] != p[1]])
    ptests.to_csv(out / "paired_tests.csv", index=False)

    # QR6 (1/2) : anomalies logiques, rappel par type de défaut
    defects = recall_by_defect(images, ["Vanilla", "B3", selected])
    defects.to_csv(out / "recall_by_defect.csv", index=False)

    # Pixel et coûts
    pix = pd.read_csv(results_dir / "pixel_metrics.csv")
    pix_t = pix[(pix.role == "test")]
    pixel_summary = (pix_t.assign(group=np.where(pix_t.condition == "clean", "clean", "shifted"))
                     .groupby(["variant", "group", "seed"])[["au_pro", "pixel_auroc"]].mean()
                     .groupby(["variant", "group"]).agg(au_pro_mean=("au_pro", "mean"), au_pro_std=("au_pro", "std"),
                                                         pixel_auroc_mean=("pixel_auroc", "mean")).reset_index())
    pixel_by_shift = pix_t.groupby(["variant", "shift"])[["au_pro"]].mean().reset_index()
    pixel_summary.to_csv(out / "summary_pixel.csv", index=False)
    pixel_by_shift.to_csv(out / "summary_pixel_by_shift.csv", index=False)
    costs = pd.read_csv(results_dir / "costs.csv")
    cost_cols = [c for c in ["bank_mb", "bank_patches", "fit_seconds", "latency_p50_ms", "latency_p95_ms", "peak_gpu_mb_category"]
                 if c in costs.columns]
    cost_summary = costs.groupby("variant")[cost_cols].mean().reset_index()
    extra_cols = [c for c in ["adapt_seconds", "calibration_seconds"] if c in pix.columns]
    cost_summary = cost_summary.merge(pix.groupby("variant")[extra_cols].mean().reset_index(), on="variant", how="left")
    cpu = results_dir / "costs_cpu.csv"                 # QR5 sur processeur (python -m src.protocol.latency_cpu)
    if cpu.exists():
        c = pd.read_csv(cpu).groupby("variant")[["latency_cpu_p50_ms", "latency_cpu_p95_ms"]].mean().reset_index()
        cost_summary = cost_summary.merge(c, on="variant", how="left")
    cost_summary.to_csv(out / "summary_costs.csv", index=False)

    # QR1, QR2, échangeabilité, résultats défavorables
    qr1 = qr1_correlation(results_dir, blocks, pix)
    qr1.to_csv(out / "qr1_drift_correlation.csv", index=False)
    qr2 = qr2_table(by_shift, clean)
    qr2.to_csv(out / "qr2_ranking_vs_calibration.csv", index=False)
    exch = exchangeability(scores, alpha, [("B3", "vanilla")] + ([(selected, sel_variant)]
                           if selected != "B3" and selected.endswith("+B3") else []))
    exch.to_csv(out / "exchangeability.csv", index=False)
    negative = negative_results(by_cat_shift(shifted), selected)
    negative.to_csv(out / "negative_results.csv", index=False)

    # Exemple recalculé
    ex_seed = sorted(scores.seed.unique())[0]
    ex_cat = sorted(scores.category.unique())[0]
    ex_cond = next((c for c in sorted(scores.condition.unique()) if c.startswith("color_temperature")), sorted(scores.condition.unique())[-1])
    example = worked_example(scores, images, alpha, ex_seed, ex_cat, ex_cond)

    qr6 = qr6_shifts(results_dir.parent / "protocol_qr6", alpha)
    h9 = h9_verdict(defects, selected)
    h8 = h8_verdict(results_dir.parent / "protocol_qr6")
    extra = extra_categories(results_dir.parent / "protocol_extra", selected) if results_dir.name != "protocol_extra" else None
    h9[0].to_csv(out / "qr6_h9_logical.csv", index=False)
    if h8:
        h8[0].to_csv(out / "qr6_h8_blur_perspective.csv", index=False)
    summary = {
        "alpha": alpha, "n_min_calibration": min_calibration_size(alpha),
        "seeds": sorted(int(s) for s in scores.seed.unique()), "categories": sorted(scores.category.unique()),
        "conditions": sorted(scores.condition.unique()),
        "n_shifted_conditions": int((scores.condition.unique() != "clean").sum()), "selected_method": selected,
        "selection_rule": f"F1 moyen maximal sur la validation, parmi les méthodes de FPR moyen ≤ {alpha} + "
                          f"{cfg['decision'].get('selection_fpr_margin', 0.05)}",
        "test_overall": boot_test.round(4).to_dict(orient="records"),
        "selected_vs_b3": boot_b3.round(4).to_dict(orient="records"),
        "by_shift": by_shift[by_shift.role == "test"].round(4).to_dict(orient="records"),
        "pixel": pixel_summary.round(4).to_dict(orient="records"),
        "costs": cost_summary.round(2).to_dict(orient="records"),
        "methods": core,
        "qr1": qr1.round(4).to_dict(orient="records"),
        "exchangeability": (exch.groupby(["method", "calibrated_on", "tested_on"])[["fpr", "recall"]].mean().round(4)
                            .reset_index().to_dict(orient="records") if not exch.empty else []),
        "negative_results": negative.round(4).to_dict(orient="records"),
        "paired_tests": ptests.round(6).to_dict(orient="records"),
        "qr6_hypotheses": {"H9": h9[1], "H8": h8[1] if h8 else "pas encore calculé"},
        "extra_categories": ({"categories": extra["categories"], "H10": extra["verdict"]} if extra else None),
        "categories_evaluated": sorted(scores.category.unique()),
        "run": {k: info.get(k) for k in ("git_commit", "device", "gpu", "torch", "duration_minutes")},
    }
    (out / "study_summary.json").write_text(json.dumps(_json_safe(summary), indent=2, ensure_ascii=False, allow_nan=False),
                                            encoding="utf-8")
    write_report(out, summary, overall, by_shift, sel_table, boot_test, boot_b3, (shading, shading_sev), qr4, pixel_summary, cost_summary,
                 clean, example, blocks, extras={"qr1": qr1, "qr2": qr2, "exch": exch, "negative": negative, "by_cat": by_cat,
                                                 "ptests": ptests, "defects": defects, "qr6": qr6,
                                                 "h8": h8, "h9": h9, "extra": extra})
    make_figures(out, by_shift, qr4, boot_test, selected, summary["n_shifted_conditions"])
    return summary


def _extra_section(extra: dict, sel_m: str) -> list[str]:
    ov, cat, b = extra["overall"], extra["by_category"], extra["boot_vs_b3"]
    fm = lambda d: d.assign(**{c: d[c].map(_fmt) for c in ["recall_mean", "fpr_mean", "f1_mean", "auroc_mean"]})
    lines = [f"Catégories jamais utilisées dans l'étude : {', '.join(extra['categories'])} ; graine 42 ; méthode {sel_m} "
             "imposée (aucun nouveau réglage) ; test, éclairages modifiés.", "",
             _md_table(fm(ov)[["method", "recall_mean", "fpr_mean", "f1_mean", "auroc_mean"]]
                       .rename(columns={"method": "Méthode", "recall_mean": "Rappel", "fpr_mean": "FPR", "f1_mean": "F1",
                                        "auroc_mean": "AUROC"})), ""]
    if not b.empty:
        r = b.iloc[0]
        lines += [f"{sel_m} face à B3 (bootstrap apparié à 95 %) : ΔF1 = {r.delta_f1_vs_B3:+.3f} "
                  f"[{r.delta_f1_ci_low:+.3f} ; {r.delta_f1_ci_high:+.3f}], ΔFPR = {r.delta_fpr_vs_B3:+.3f} "
                  f"[{r.delta_fpr_ci_low:+.3f} ; {r.delta_fpr_ci_high:+.3f}].", ""]
    lines += ["Par catégorie :", "",
              _md_table(fm(cat)[["category", "method", "recall_mean", "fpr_mean", "f1_mean", "auroc_mean"]]
                        .rename(columns={"category": "Catégorie", "method": "Méthode", "recall_mean": "Rappel",
                                         "fpr_mean": "FPR", "f1_mean": "F1", "auroc_mean": "AUROC"})), "",
              f"**H10 : {extra['verdict']}** (critère : F1 ≥ B3, F1 > Vanilla et FPR < B3, catégories réunies)."]
    return lines


def write_report(out, s, overall, by_shift, sel, boot, boot_b3, shading_pair, qr4, pixel, costs, clean, example, blocks,
                 extras=None):
    shading, shading_sev = shading_pair
    extras = extras or {}
    qr1, qr2, exch, negative = (extras.get(k, pd.DataFrame()) for k in ("qr1", "qr2", "exch", "negative"))
    ptests, defects = extras.get("ptests", pd.DataFrame()), extras.get("defects", pd.DataFrame())
    qr6, h8, h9, extra = extras.get("qr6"), extras.get("h8"), extras.get("h9"), extras.get("extra")
    qr3 = qr3_table(overall, costs, s["alpha"])
    van_fit = costs.set_index("variant").fit_seconds.get("vanilla", np.nan) if not costs.empty else np.nan
    sel_m = s["selected_method"]
    if not defects.empty:
        piv = defects.pivot_table(index=["category", "defect_type", "logical"], columns=["method", "lighting"], values="recall").reset_index()
        piv.columns = [" ".join(str(x) for x in c if x != "").strip() if isinstance(c, tuple) else c for c in piv.columns]
        keep = ["category", "defect_type", "logical", "Vanilla origine", "Vanilla modifié", "B3 modifié", f"{sel_m} modifié"]
        defects_tab = piv[[c for c in keep if c in piv.columns]].copy()
        for c in defects_tab.columns[3:]:
            defects_tab[c] = defects_tab[c].map(_fmt)
        defects_tab["logical"] = defects_tab.logical.map({True: "**logique**", False: "aspect"})
        defects_tab = defects_tab.rename(columns={"category": "Catégorie", "defect_type": "Défaut", "logical": "Nature"})
    else:
        defects_tab = pd.DataFrame()
    t = overall[overall.role == "test"].copy()
    alpha = s["alpha"]
    lines = [
        "# Résultats du protocole commun (généré automatiquement)", "",
        f"Graines : {s['seeds']} · catégories : {', '.join(s['categories'])} · α = {alpha} "
        f"(au moins {s['n_min_calibration']} images de calibration) · commit {str(s['run'].get('git_commit'))[:8]}",
        "", "Tous les chiffres sont recalculables depuis `results/protocol/scores.csv.gz` "
        "(`python -m src.protocol.analyze_protocol`).", "",
        "## 1. Choix de la méthode, sur la validation uniquement", "",
        f"Règle fixée avant le test : {s['selection_rule']}. **Méthode retenue : {s['selected_method']}.**", "",
        _md_table(sel.assign(f1=sel.f1.map(_fmt), fpr=sel.fpr.map(_fmt), recall=sel.recall.map(_fmt))
                  .rename(columns={"method": "Méthode", "f1": "F1", "fpr": "FPR", "recall": "Rappel", "admissible": "FPR admissible"})),
        "", f"## 2. Test, éclairages modifiés ({s['n_shifted_conditions']} conditions), intervalles bootstrap appariés à 95 %", "",
        "Rappel et FPR sont présentés ensemble : une baisse des fausses alertes ne doit pas masquer des défauts manqués.", "",
        _md_table(pd.DataFrame([{"Méthode": r["method"], "Rappel": _ci(r, "recall"), "FPR": _ci(r, "fpr"), "F1": _ci(r, "f1"),
                                 "Δ F1 vs Vanilla": "–" if r["method"] == "Vanilla" else
                                 f"{_fmt(r.get('delta_f1_vs_Vanilla'))} [{_fmt(r.get('delta_f1_ci_low'))} ; {_fmt(r.get('delta_f1_ci_high'))}]"}
                                for r in boot.to_dict(orient="records")])),
        "", "Moyenne ± écart-type entre graines, avec le nombre moyen de défauts manqués et de fausses alertes par bloc :", "",
        _md_table(pd.DataFrame([{"Méthode": r.method, "Rappel": f"{_fmt(r.recall_mean)} ± {_fmt(r.recall_std)}",
                                 "FPR": f"{_fmt(r.fpr_mean)} ± {_fmt(r.fpr_std)}", "F1": f"{_fmt(r.f1_mean)} ± {_fmt(r.f1_std)}",
                                 "AUROC": _fmt(r.auroc_mean), "AP": _fmt(r.ap_mean),
                                 "FPR à rappel 90 %": _fmt(r.fpr_at_recall90_mean),
                                 "FPR − α": _fmt(r.calibration_gap_mean),
                                 "Défauts manqués": _fmt(r.missed_defects_mean, 1),
                                 "Fausses alertes": _fmt(r.false_alarms_mean, 1)} for r in t.itertuples()])),
        "", "« FPR à rappel 90 % » compare les méthodes à rappel égal (seuil choisi sur les données évaluées : "
        "diagnostic de classement, comme l'AUROC). « FPR − α » est l'écart de calibration : proche de 0 ou négatif, "
        "la promesse du seuil conforme est tenue.", "",
        "", "## 3. Méthode retenue face à B3", "",
        _md_table(pd.DataFrame([{"Méthode": r["method"], "Rappel": _ci(r, "recall"), "FPR": _ci(r, "fpr"), "F1": _ci(r, "f1"),
                                 "Δ F1 vs B3": "–" if r["method"] == "B3" else
                                 f"{_fmt(r.get('delta_f1_vs_B3'))} [{_fmt(r.get('delta_f1_ci_low'))} ; {_fmt(r.get('delta_f1_ci_high'))}]"}
                                for r in boot_b3.to_dict(orient="records")])),
        "", "Un intervalle de différence qui contient 0 signifie que le gain n'est **pas établi**.", "",
        "## 3 bis. Tests appariés (Wilcoxon signé, correction de Holm)", "",
        ("Mêmes blocs que plus haut (graine × catégorie × éclairage modifié, test) ; pour chaque paire, l'écart A − B bloc "
         "par bloc. « Part des blocs où A fait mieux » : pour le FPR, mieux veut dire plus bas, donc l'écart négatif. "
         "Les blocs partagent les mêmes images d'origine : ces p-valeurs complètent les intervalles bootstrap, elles ne les remplacent pas.")
        if not ptests.empty else "(pas assez de blocs)", "",
        _md_table(ptests.assign(mean_diff=ptests.mean_diff.map(lambda x: f"{x:+.3f}"),
                                median_diff=ptests.median_diff.map(lambda x: f"{x:+.3f}"),
                                share_better=[_fmt(1 - v if m == "fpr" else v, 2) for v, m in zip(ptests.share_better, ptests.metric)],
                                p_value=ptests.p_value.map(lambda x: f"{x:.1e}"), p_holm=ptests.p_holm.map(lambda x: f"{x:.1e}"))
                  .rename(columns={"method": "A", "versus": "B", "metric": "Mesure", "n_blocks": "Blocs", "mean_diff": "Écart moyen",
                                   "median_diff": "Écart médian", "share_better": "Part des blocs où A fait mieux",
                                   "p_value": "p", "p_holm": "p (Holm)"})) if not ptests.empty else "", "",
        "## 3 ter. QR3 : quelle brique aide quoi ?", "",
        ("Chaque brique **seule**, face à Vanilla, sur le test (éclairages modifiés, 3 graines). Classement : écart "
         "d'AUROC, qui ne dépend d'aucune limite. Calibration : écart de FPR avec la limite propre à la méthode, et "
         "distance à α. B3 ne touche pas aux scores : son écart d'AUROC est nul par construction.") if not qr3.empty else "", "",
        _md_table(qr3.assign(d_auroc=qr3.d_auroc.map(lambda x: f"{x:+.3f}"), d_fpr=qr3.d_fpr.map(lambda x: f"{x:+.3f}"),
                             fpr_minus_alpha=qr3.fpr_minus_alpha.map(lambda x: f"{x:+.3f}"),
                             d_recall=qr3.d_recall.map(lambda x: f"{x:+.3f}"),
                             bank_patches=qr3.bank_patches.map(lambda x: _fmt(x, 0)),
                             fit_seconds=qr3.fit_seconds.map(lambda x: _fmt(x, 0)))
                  .drop(columns="method")
                  .rename(columns={"brick": "Brique", "d_auroc": "Δ AUROC (classement)", "d_fpr": "Δ FPR (calibration)",
                                   "fpr_minus_alpha": "FPR − α", "d_recall": "Δ rappel", "bank_patches": "Patchs en banque",
                                   "fit_seconds": "Construction (s)"})) if not qr3.empty else "", "",
        (f"Construction de Vanilla : {_fmt(van_fit, 0)} s ; CORAL réutilise la banque de Vanilla, son temps ne compte que "
         f"le calcul des moments. B1 garde le même nombre de patchs (budget égal) mais coûte plus à la construction. Hypothèses H3a à H3d et leur verdict : `docs/HYPOTHESES.md`."
         if not qr3.empty else ""), "",
        "## 4. Par type d'éclairage (test)", "",
        _md_table(by_shift[(by_shift.role == "test") & by_shift.method.isin(["Vanilla", "B3", s["selected_method"]])]
                  .assign(F1=lambda d: d.f1_mean.map(_fmt), Rappel=lambda d: d.recall_mean.map(_fmt),
                          FPR=lambda d: d.fpr_mean.map(_fmt), AUROC=lambda d: d.auroc_mean.map(_fmt))
                  [["method", "shift", "Rappel", "FPR", "F1", "AUROC"]].rename(columns={"method": "Méthode", "shift": "Éclairage"})),
        "", "## 5. Échecs sous ombrage : défauts manqués par type (test, sévérités 1 à 3, toutes graines)", "",
        _md_table(shading[shading.method.isin(["B3", s["selected_method"]])].sort_values(["category", "recall"])
                  .assign(recall=lambda d: d.recall.map(_fmt))
                  .rename(columns={"method": "Méthode", "category": "Catégorie", "defect_type": "Défaut", "defects": "Défauts",
                                   "missed": "Manqués", "recall": "Rappel"})),
        "", "Par intensité de l'ombrage (toutes catégories) :", "",
        _md_table(shading_sev[shading_sev.method.isin(["Vanilla", "B3", s["selected_method"]])]
                  .assign(recall=lambda d: d.recall.map(_fmt))
                  .rename(columns={"method": "Méthode", "severity": "Intensité", "defects": "Défauts",
                                   "missed": "Manqués", "recall": "Rappel"})),
        "", "## 6. QR4 : nombre d'images de calibration", "",
        f"Avec α = {alpha}, un seuil fini exige n ≥ {s['n_min_calibration']} ; en dessous, le seuil est infini et aucun défaut n'est signalé.", "",
        _md_table(qr4.assign(**{c: qr4[c].map(_fmt) for c in ["fpr_mean", "fpr_p90", "recall_mean", "f1_mean", "finite_share"]})
                  .rename(columns={"method": "Méthode", "n": "n", "fpr_mean": "FPR moyen", "fpr_p90": "FPR (90ᵉ centile)",
                                   "recall_mean": "Rappel", "f1_mean": "F1", "finite_share": "Part de seuils finis",
                                   "draws": "Tirages", "n_categories": "Catégories"})) if not qr4.empty else "(pas assez d'images de calibration)",
        "", "n = 0 : aucune image du nouvel éclairage, la limite d'origine est gardée. Les grandes valeurs de n ne sont possibles "
        "que pour les catégories qui ont assez d'images de calibration (colonne « Catégories »).",
        "", "## 7. Localisation (AU-PRO à FPR pixel 30 %, test)", "",
        "B3 ne modifie que le seuil image : sa localisation est celle de Vanilla.", "",
        _md_table(pixel.assign(**{c: pixel[c].map(_fmt) for c in ["au_pro_mean", "au_pro_std", "pixel_auroc_mean"]})
                  .rename(columns={"variant": "Variante", "group": "Éclairage", "au_pro_mean": "AU-PRO", "au_pro_std": "écart-type",
                                   "pixel_auroc_mean": "AUROC pixel"})),
        "", "## 8. Coûts (QR5)", "",
        _md_table(costs.assign(**{c: costs[c].map(lambda x: _fmt(x, 1)) for c in costs.columns if c != "variant"})
                  .rename(columns={"variant": "Variante", "bank_mb": "Banque (Mo)", "bank_patches": "Patchs en banque",
                                   "fit_seconds": "Construction (s)",
                                   "latency_p50_ms": "Latence GPU p50 (ms)", "latency_p95_ms": "Latence GPU p95 (ms)",
                                   "latency_cpu_p50_ms": "Latence processeur p50 (ms)",
                                   "latency_cpu_p95_ms": "Latence processeur p95 (ms)",
                                   "peak_gpu_mb_category": "Pic mémoire GPU (Mo)",
                                   "adapt_seconds": "Adaptation B2 (s)", "calibration_seconds": "Calibration B3 (s)"})),
        "", "Latence : une image, carte de chaleur comprise, après 5 passages d'échauffement, sur 30 répétitions ; GPU : "
        "l'appareil indiqué dans run_info.json. "
        + ("Processeur : mêmes artefacts et même mesure, refaite hors GPU (`costs_cpu.csv`) ; les variantes qui "
           "s'adaptent à chaque éclairage (AdaBN, DUA, CORAL) n'y figurent pas. " if "latency_cpu_p50_ms" in costs.columns else
           "Latence sur processeur pas encore mesurée (`python -m src.protocol.latency_cpu --data-root …`). ") +
        "B3 ne change que le seuil : il ne coûte rien de plus à l'inférence. "
        "B1 garde exactement autant de patchs que Vanilla (budget égal) : son surcoût est à la construction, pas à l'inférence. "
        "Le pic mémoire GPU est mesuré par catégorie, toutes variantes chargées ; le pic de RAM du processus est dans run_info.json.", "",
        "## 9. Éclairage d'origine (contrôle)", "",
        _md_table(clean[clean.role == "test"].assign(F1=lambda d: d.f1_mean.map(_fmt), FPR=lambda d: d.fpr_mean.map(_fmt),
                                                       Rappel=lambda d: d.recall_mean.map(_fmt))[["method", "Rappel", "FPR", "F1"]]
                  .rename(columns={"method": "Méthode"})),
        "", "## 10. Exemple recalculé à la main", "", example, "",
        "## 11. QR1 : la dérive des statistiques du réseau explique-t-elle la baisse ?", "",
        ("Corrélation de Spearman, sur tous les blocs (graine × catégorie × éclairage), entre la dérive moyenne des "
         "statistiques de canal d'une couche et la baisse de Vanilla par rapport à l'éclairage d'origine. Les blocs "
         "partagent les mêmes images : la p-valeur est indicative.") if not qr1.empty else "(pas de fichier feature_drift.csv)", "",
        _md_table(qr1.assign(spearman_rho=qr1.spearman_rho.map(_fmt), p_value=qr1.p_value.map(_fmt),
                             drift_mean=qr1.drift_mean.map(_fmt))
                  .rename(columns={"layer": "Couche", "performance_drop": "Baisse de", "spearman_rho": "ρ de Spearman",
                                   "p_value": "p", "n_blocks": "Blocs", "drift_mean": "Dérive moyenne"})) if not qr1.empty else "", "",
        "## 12. QR2 : classement ou calibration ?", "",
        "Si l'AUROC baisse peu alors que le F1 au seuil source s'effondre, le problème vient surtout du seuil "
        "(calibration), corrigeable par B3 ; si l'AUROC baisse aussi, il faut corriger les caractéristiques (B1, B2).", "",
        _md_table(qr2.assign(**{c: qr2[c].map(_fmt) for c in qr2.columns if c != "shift"})
                  .rename(columns={"shift": "Éclairage", "auroc_clean": "AUROC origine", "auroc_shifted": "AUROC modifié",
                                   "f1_source_threshold": "F1 seuil source", "f1_b3": "F1 B3", "f1_oracle": "F1 oracle",
                                   "auroc_drop": "Baisse AUROC", "f1_gap_source_vs_oracle": "Écart F1 oracle − source"}))
        if not qr2.empty else "", "",
        "## 13. Limite de B3 : l'éclairage continue de dériver après la calibration", "",
        ("La garantie conforme suppose que les images de calibration ressemblent aux pièces contrôlées. Ici, la limite "
         "est calibrée sous l'intensité 1 d'un éclairage, puis utilisée quand l'éclairage passe à l'intensité 2 ou 3 ; "
         f"à comparer avec une limite recalibrée sur place. Un FPR au-dessus de α = {alpha} montre que la garantie ne tient plus.")
        if not exch.empty else "(nécessite les intensités 1 à 3 : mode complet)", "",
        _md_table(exch.groupby(["method", "tested_on", "calibrated_on"])[["fpr", "recall"]].mean().reset_index()
                  .assign(fpr=lambda d: d.fpr.map(_fmt), recall=lambda d: d.recall.map(_fmt))
                  .rename(columns={"method": "Méthode", "tested_on": "Testé sous", "calibrated_on": "Limite calibrée sous",
                                   "fpr": "FPR", "recall": "Rappel"})) if not exch.empty else "", "",
        "## 14. Résultats défavorables", "",
        (f"Cas du test (catégorie × éclairage, moyenne sur graines et intensités) où {s['selected_method']} perd plus de "
         "0,05 de F1 face à Vanilla, ou de rappel ou de F1 face à B3. Les FPR sont rappelés pour juger le compromis :")
        if not negative.empty else
        f"Aucun cas où {s['selected_method']} perd plus de 0,05 de F1 face à Vanilla, ni de rappel ou de F1 face à B3.", "",
        _md_table(negative.assign(**{c: negative[c].map(_fmt) for c in ("selected", "reference", "delta", "fpr_selected", "fpr_reference")})
                  .rename(columns={"category": "Catégorie", "shift": "Éclairage", "versus": "Face à", "metric": "Mesure",
                                   "selected": s["selected_method"], "reference": "Référence", "delta": "Écart",
                                   "fpr_selected": f"FPR {s['selected_method']}", "fpr_reference": "FPR référence"}))
        if not negative.empty else "", "",
        "## 15. QR6 (1/2) : anomalies logiques", "",
        ("Rappel par type de défaut, test. Les anomalies **logiques** sont celles où la pièce est intacte mais retournée "
         "ou mal placée (`metal_nut/flip`, `transistor/misplaced`) ; les autres sont des défauts d'aspect (rayure, "
         "trou, couleur…). Hypothèse H9 dans `docs/HYPOTHESES.md`.") if not defects_tab.empty else "", "",
        _md_table(defects_tab) if not defects_tab.empty else "", "",
        (f"**H9 : {h9[1]}.** " + " ; ".join(f"{r.category}/{r.defect_type} : {_fmt(r.recall_logical)} contre "
                                           f"{_fmt(r.recall_others_mean)} pour les autres défauts (écart {r.gap:+.3f})"
                                           for r in h9[0].itertuples()) + f" — méthode {sel_m}, éclairages modifiés.")
        if h9 is not None and not h9[0].empty else "", "",
        "## 16. QR6 (2/2) : flou et perspective (décalages non photométriques)", "",
        ("Graine 42, même protocole, deux décalages qui ne touchent pas la lumière (`results/protocol_qr6`). "
         "Hypothèse H8 dans `docs/HYPOTHESES.md`.") if qr6 is not None else
        ("Pas encore calculé : `python -m src.protocol.run_protocol --seeds 42 --shifts blur perspective --variants instance_norm "
         "--b1-variants --out results/protocol_qr6`, puis `python -m src.protocol.analyze_protocol --results results/protocol_qr6`."), "",
        _md_table(qr6.assign(**{c: qr6[c].map(_fmt) for c in ["recall_mean", "fpr_mean", "f1_mean", "auroc_mean"]})
                  .rename(columns={"method": "Méthode", "shift": "Décalage", "recall_mean": "Rappel", "fpr_mean": "FPR",
                                   "f1_mean": "F1", "auroc_mean": "AUROC"})) if qr6 is not None else "", "",
        (f"**H8 : {h8[1]}.** Intensité 3 : " + " ; ".join(
            f"{'flou' if r.shift == 'blur' else 'perspective'} : AUROC {_fmt(r.auroc_vanilla)} → {_fmt(r.auroc_instance_norm)} "
            f"({r.auroc_gain:+.3f}), FPR Vanilla {_fmt(r.fpr_vanilla)} → B3 {_fmt(r.fpr_b3)}" for r in h8[0].itertuples()) + ".")
        if h8 is not None and not h8[0].empty else "", "",
        "## 17. Et sur d'autres catégories ? (méthode figée, hypothèse H10)", "",
        *(_extra_section(extra, extra["method"]) if extra else [
            "Pas encore calculé : `notebooks/categories_kaggle.ipynb` (bottle, tile, wood, graine 42, méthode figée)."]), "",
        "## Limites", "",
        f"- Catégories évaluées : {', '.join(s['categories'])}.",
        "- Changements d'éclairage synthétiques ; validation sous éclairage réel à part (MVTec AD 2, `docs/MVTEC_AD2.md`).",
        "- Les graines font varier à la fois le découpage et le coreset.",
        "- Les intervalles bootstrap rééchantillonnent les images de test à seuil fixé : ils n'incluent pas la variabilité de la calibration (voir QR4 pour cet effet).",
        "- Les différentes conditions d'éclairage réutilisent les mêmes images originales : elles ne sont pas indépendantes.",
        "- La garantie de B3 est **marginale** (en moyenne sur les images d'un même éclairage) : elle ne promet rien image "
        "par image, ni si l'éclairage continue de dériver après la calibration (voir la section 13).",
    ]
    (out / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _label_points(fig, ax, points):
    """Place chaque étiquette à côté de son point sans chevaucher les autres étiquettes ni les points."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    taken = [ax.transData.transform((x, y)) for x, y, _, _ in points]
    boxes = []
    offsets = [(8, 6), (8, -14), (-8, 6), (-8, -14), (8, 18), (-8, 18), (8, -26), (-8, -26), (0, 22), (0, -30)]
    for x, y, text, key in sorted(points, key=lambda p: not p[3]):          # méthodes mises en avant d'abord
        best = None
        for dx, dy in offsets:
            t = ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=8.5 if key else 7,
                            color="#1C2B36" if key else "#6B7480", ha="left" if dx >= 0 else "right", va="center", zorder=4)
            bb = t.get_window_extent(renderer).expanded(1.04, 1.15)
            clash = sum(bb.overlaps(o) for o in boxes) + sum(bb.contains(px, py) for px, py in taken)
            inside = ax.get_window_extent(renderer).contains(bb.x0, bb.y0) and ax.get_window_extent(renderer).contains(bb.x1, bb.y1)
            score = clash + (0 if inside else 5)
            if best is None or score < best[0]:
                if best is not None:
                    best[1].remove()
                best = (score, t, bb)
            else:
                t.remove()
            if score == 0:
                break
        boxes.append(best[2])


def make_figures(out, by_shift, qr4, boot, selected, n_shifted):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {"Vanilla": "#C9761C", "B3": "#3567B0", selected: "#B0347A"}   # mêmes couleurs que l'interface
    # 1. Rappel vs FPR avec intervalles
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    recs = boot.to_dict(orient="records")
    for r in recs:
        c = colors.get(r["method"], "#C5CAD3")
        ax.errorbar(r["fpr"], r["recall"], xerr=[[r["fpr"] - r["fpr_ci_low"]], [r["fpr_ci_high"] - r["fpr"]]],
                    yerr=[[r["recall"] - r["recall_ci_low"]], [r["recall_ci_high"] - r["recall"]]],
                    fmt="o", color=c, ms=7, capsize=3, lw=1.2, zorder=3 if r["method"] in colors else 2)
    _label_points(fig, ax, [(r["fpr"], r["recall"], r["method"], r["method"] in colors) for r in recs])
    ax.set_xlabel("Taux de fausses alertes (FPR)")
    ax.set_ylabel("Rappel (défauts détectés)")
    ax.set_title(f"Test, {n_shifted} éclairages modifiés : rappel vs fausses alertes (IC 95 %)", fontsize=10)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out / "fig_recall_vs_fpr.png", dpi=160)
    plt.close(fig)

    # 2. F1 par éclairage
    t = by_shift[(by_shift.role == "test") & by_shift.method.isin(list(colors))]
    shifts = sorted(t["shift"].unique())
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    w = 0.8 / max(1, len(colors))
    for i, m in enumerate(colors):
        d = t[t.method == m].set_index("shift").reindex(shifts)
        ax.bar(np.arange(len(shifts)) + (i - (len(colors) - 1) / 2) * w, d.f1_mean, w * 0.92, yerr=d.f1_std,
               color=colors[m], label=m, capsize=2)
    ax.set_xticks(np.arange(len(shifts)), shifts, rotation=15)
    ax.set_ylabel("F1 (moyenne sur graines)")
    ax.set_ylim(0, 1.05)
    ax.legend(frameon=False, fontsize=9)
    ax.set_title("F1 par type d'éclairage (test, sévérités 1 à 3)", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "fig_f1_by_shift.png", dpi=160)
    plt.close(fig)

    # 3. QR4
    if not qr4.empty:
        fig, ax = plt.subplots(figsize=(6.4, 4.0))
        for m, g in qr4.groupby("method"):
            ax.plot(g.n, g.fpr_mean, "o-", color=colors.get(m, "#555"), label=f"{m} : FPR moyen")
            ax.plot(g.n, g.fpr_p90, "o--", color=colors.get(m, "#555"), alpha=0.6, label=f"{m} : FPR 90ᵉ centile")
        ax.set_xlabel("Images de calibration n")
        ax.set_ylabel("FPR sur le test")
        ax.legend(frameon=False, fontsize=8)
        ax.grid(alpha=0.25)
        ax.set_title("QR4 : combien d'images normales cibles faut-il ?", fontsize=10)
        fig.tight_layout()
        fig.savefig(out / "fig_qr4_calibration_size.png", dpi=160)
        plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    ap.add_argument("--results", help="dossier des sorties de run_protocol (sinon celui de la config)")
    ap.add_argument("--fixed-method", help="imposer la méthode retenue au lieu de la choisir sur la validation "
                                           "(ex. « B2-Instance Norm+B3 » pour l'extension à d'autres catégories)")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    results = Path(args.results) if args.results else Path(cfg["output"]["dir"])
    results = results if results.is_absolute() else REPO_ROOT / results
    s = analyze(results, cfg, args.fixed_method)
    print(f"✓ Méthode retenue sur la validation : {s['selected_method']}")
    print(f"✓ Rapport : {results / 'summary' / 'REPORT.md'}")


if __name__ == "__main__":
    main()
