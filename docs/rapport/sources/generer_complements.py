"""Tableaux et chiffres ajoutés au rapport (QR3, tests appariés, QR6, MVTec AD 2, comparaisons DUA/STFPM,
nouvelles catégories). Tout est lu dans les fichiers de résultats du dépôt : rien n'est recopié à la main.

    python generer_rapport.py --results <depot>/results/protocol      (depuis la racine du dépôt)
    python generer_complements.py --repo <depot>

Un calcul pas encore fait (fichier absent) donne une macro \\RxxxDispo = 0 : le rapport le dit au lieu d'inventer.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from generer_rapport import GEN, cat, num, pct, table, tex  # noqa: E402

FR = {"Vanilla": "Vanilla", "B3": "B3", "B2-Instance Norm": "B2-Instance Norm", "B2-Instance Norm+B3": "B2-IN + B3",
      "B2-AdaBN": "B2-AdaBN", "B2-AdaBN+B3": "B2-AdaBN + B3", "B2-CORAL": "B2-CORAL", "B2-Flat-field": "B2-Flat-field", "B1": "B1",
      "B2-DUA": "B2-DUA", "B2-DUA+B3": "B2-DUA + B3", "STFPM": "STFPM", "STFPM+B3": "STFPM + B3"}
METRIC = {"f1": "F1", "fpr": "FPR", "auroc": "AUROC", "recall": "rappel"}


def signed(x, d=3) -> str:
    s = f"{x:+.{d}f}".replace(".", "{,}").replace("-", "−")
    return s


def pval(p) -> str:
    return "$< 10^{-3}$" if p < 1e-3 else num(p, 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    a = ap.parse_args()
    R = a.repo / "results"
    S = R / "protocol" / "summary"
    M: dict[str, str] = {}
    study = json.loads((S / "study_summary.json").read_text(encoding="utf-8"))
    sel = study["selected_method"]
    alpha = study["alpha"]

    # ---------------------------------------------------------------- QR3 : chaque brique seule face à Vanilla
    sys.path.insert(0, str(a.repo))
    from src.protocol.analyze_protocol import qr3_table
    ov = pd.read_csv(S / "summary_overall.csv")
    costs = pd.read_csv(S / "summary_costs.csv")
    q3 = qr3_table(ov, costs, alpha)
    rows = [[tex(r.brick), signed(r.d_auroc), signed(r.d_fpr), signed(r.fpr_minus_alpha), signed(r.d_recall),
             num(r.fit_seconds, 0)] for r in q3.itertuples()]
    table(GEN / "tab_qr3.tex", "lrrrrr", ["Brique seule", "$\\Delta$AUROC", "$\\Delta$FPR", "FPR $-\\ \\alpha$",
                                          "$\\Delta$rappel", "Constr. (s)"], rows)
    q = q3.set_index("method")
    M["QRtroisBtroisFPR"] = signed(q.loc["B3", "d_fpr"])
    M["QRtroisINAuroc"] = signed(q.loc["B2-Instance Norm", "d_auroc"])
    M["QRtroisINFPR"] = signed(q.loc["B2-Instance Norm", "d_fpr"])
    M["QRtroisBunAuroc"] = signed(q.loc["B1", "d_auroc"])
    M["QRtroisAdaAuroc"] = signed(q.loc["B2-AdaBN", "d_auroc"])

    # ---------------------------------------------------------------- tests appariés (Wilcoxon + Holm)
    pt = pd.read_csv(S / "paired_tests.csv")
    rows = []
    for r in pt.itertuples():
        better = 1 - r.share_better if r.metric == "fpr" else r.share_better
        rows.append([f"{tex(FR.get(r.method, r.method))} / {tex(FR.get(r.versus, r.versus))}", METRIC[r.metric],
                     signed(r.mean_diff), pct(better, 0), pval(r.p_holm)])
    table(GEN / "tab_tests_apparies.tex", "llrrr", ["A / B", "Mesure", "Écart moyen A $-$ B", "Blocs où A fait mieux",
                                                    "$p$ (Holm)"], rows)
    k = pt[(pt.method == sel) & (pt.versus == "B3")].set_index("metric")
    M["TestNBlocs"] = str(int(pt.n_blocks.iloc[0]))
    M["TestSelBtroisFone"] = pct(k.loc["f1", "share_better"], 0)
    M["TestSelBtroisFPR"] = pct(1 - k.loc["fpr", "share_better"], 0)
    M["TestMaxP"] = pval(pt.p_holm.max())

    # ---------------------------------------------------------------- QR4 : n = 0
    q4 = pd.read_csv(S / "qr4_calibration_size.csv").set_index(["method", "n"])
    M["QRquatreZeroSel"] = pct(q4.loc[(sel, 0), "fpr_mean"])
    M["QRquatreZeroBtrois"] = pct(q4.loc[("B3", 0), "fpr_mean"])

    # ---------------------------------------------------------------- QR6 : anomalies logiques (H9)
    h9 = pd.read_csv(S / "qr6_h9_logical.csv").set_index(["category", "defect_type"])
    M["HneufFlip"] = pct(h9.loc[("metal_nut", "flip"), "recall_logical"])
    M["HneufFlipAutres"] = pct(h9.loc[("metal_nut", "flip"), "recall_others_mean"])
    M["HneufMis"] = pct(h9.loc[("transistor", "misplaced"), "recall_logical"])
    M["HneufMisAutres"] = pct(h9.loc[("transistor", "misplaced"), "recall_others_mean"])
    M["HneufVerdict"] = study["qr6_hypotheses"]["H9"].split(" (")[0]
    h8 = S / "qr6_h8_blur_perspective.csv"
    M["QRsixDispo"] = "1" if h8.exists() else "0"
    M["HhuitVerdict"] = study["qr6_hypotheses"]["H8"].split(" (")[0]
    if h8.exists():
        d = pd.read_csv(h8).set_index("shift")
        for sh, key in (("blur", "Flou"), ("perspective", "Persp")):
            M[f"Hhuit{key}Gain"] = signed(d.loc[sh, "auroc_gain"]) if sh in d.index else "--"
            M[f"Hhuit{key}FPRvan"] = num(d.loc[sh, "fpr_vanilla"]) if sh in d.index else "--"
            M[f"Hhuit{key}FPRbtrois"] = num(d.loc[sh, "fpr_b3"]) if sh in d.index else "--"

    q6 = R / "protocol_qr6" / "summary"
    if (q6 / "summary_by_shift.csv").exists():
        by = pd.read_csv(q6 / "summary_by_shift.csv"); cl = pd.read_csv(q6 / "summary_clean.csv")
        by, cl = by[by.role == "test"], cl[cl.role == "test"].assign(shift="origine")
        d = pd.concat([cl, by], ignore_index=True)
        SH = {"origine": "lumière d'origine", "blur": "flou", "perspective": "perspective"}
        rows = []
        for sh, lab in SH.items():
            rows.append(f"\\multicolumn{{5}}{{l}}{{\\textit{{{lab}}}}} \\\\")
            for m in ["Vanilla", "B3", "B2-Instance Norm", "B2-Instance Norm+B3"]:
                r = d[(d["shift"] == sh) & (d.method == m)]
                if len(r):
                    r = r.iloc[0]
                    name = tex(FR.get(m, m)); name = f"\\textbf{{{name}}}" if m == sel else name
                    rows.append([name, num(r.recall_mean), num(r.fpr_mean), num(r.f1_mean), num(r.auroc_mean)])
        table(GEN / "tab_qr6.tex", "lrrrr", ["Méthode", "Rappel", "FPR", "F1", "AUROC"], rows)
        g = lambda sh, m, k: d[(d["shift"] == sh) & (d.method == m)].iloc[0][k]
        M["QRsixOrigAuroc"] = num(g("origine", "Vanilla", "auroc_mean"))
        M["QRsixFlouAuroc"] = num(g("blur", "Vanilla", "auroc_mean"))
        M["QRsixPerspAuroc"] = num(g("perspective", "Vanilla", "auroc_mean"))
        M["QRsixFlouSelRecall"] = num(g("blur", sel, "recall_mean"))
        M["QRsixFlouSelFPR"] = num(g("blur", sel, "fpr_mean"))
        M["QRsixPerspSelFone"] = num(g("perspective", sel, "f1_mean"))
        M["QRsixFlouSelFone"] = num(g("blur", sel, "f1_mean"))

    # ---------------------------------------------------------------- MVTec AD 2
    b = R / "mvtec_ad2" / "bootstrap.csv"
    M["ADdeuxDispo"] = "1" if b.exists() else "0"
    if b.exists():
        b = pd.read_csv(b)
        V = {"vanilla": "Vanilla", "instance_norm": "B2-Instance Norm", "b1": "B1"}
        D = {"origine": "limite d'origine", "b3_autres": "B3, autres éclairages"}
        rows = []
        for dn, dl in D.items():
            rows.append(f"\\multicolumn{{5}}{{l}}{{\\textit{{{dl}}}}} \\\\")
            for v, vl in V.items():
                g = lambda m: b[(b.decision == dn) & (b.variant == v) & (b.metric == m)].iloc[0]
                f1 = g("f1")
                delta = "--" if pd.isna(f1.delta_vs_vanilla) else \
                    f"{signed(f1.delta_vs_vanilla)} {{\\footnotesize [{signed(f1.delta_low)} ; {signed(f1.delta_high)}]}}"
                rows.append([vl, num(g("recall").value), num(g("fpr").value), num(f1.value), delta])
        table(GEN / "tab_ad2.tex", "lrrrr", ["Méthode", "Rappel", "FPR", "F1", "$\\Delta$F1 vs Vanilla [IC 95\\,\\%]"], rows)
        g = lambda dn, v, m: b[(b.decision == dn) & (b.variant == v) & (b.metric == m)].iloc[0]
        M["ADVanRecall"] = num(g("origine", "vanilla", "recall").value)
        M["ADVanFPR"] = num(g("origine", "vanilla", "fpr").value)
        M["ADVanFPRhi"] = num(g("origine", "vanilla", "fpr").ci_high)
        r = g("origine", "instance_norm", "f1")
        M["ADINDelta"] = signed(r.delta_vs_vanilla)
        M["ADINDeltaLo"], M["ADINDeltaHi"] = signed(r.delta_low), signed(r.delta_high)
        r = g("origine", "b1", "f1")
        M["ADBunDelta"] = signed(r.delta_vs_vanilla)
        M["ADBunDeltaLo"], M["ADBunDeltaHi"] = signed(r.delta_low), signed(r.delta_high)
        M["ADBtroisRecall"] = num(g("b3_autres", "vanilla", "recall").value)
        M["ADBtroisFone"] = num(g("b3_autres", "vanilla", "f1").value)
        M["ADVanFone"] = num(g("origine", "vanilla", "f1").value)

    # ---------------------------------------------------------------- comparaisons DUA / STFPM
    c = R / "comparaisons" / "comparaisons_test.csv"
    M["CompDispo"] = "1" if c.exists() else "0"
    if c.exists():
        t = pd.read_csv(c).set_index("method")
        vv = pd.read_csv(R / "comparaisons" / "bootstrap_vs_vanilla.csv").set_index("method")
        fs = R / "comparaisons" / "bootstrap_vs_methode_retenue.csv"
        vs = pd.read_csv(fs).set_index("method") if fs.exists() else None
        rows = []
        for m in vv.index:
            d = vv.loc[m]
            dv = "--" if pd.isna(d.get("delta_f1_vs_Vanilla")) else \
                f"{signed(d['delta_f1_vs_Vanilla'])} {{\\footnotesize [{signed(d['delta_f1_ci_low'])} ; {signed(d['delta_f1_ci_high'])}]}}"
            ds = "--"
            if vs is not None and m in vs.index and not pd.isna(vs.loc[m].get(f"delta_f1_vs_{sel}")):
                e = vs.loc[m]
                ds = f"{signed(e[f'delta_f1_vs_{sel}'])} {{\\footnotesize [{signed(e['delta_f1_ci_low'])} ; {signed(e['delta_f1_ci_high'])}]}}"
            name = tex(FR.get(m, m))
            if m == sel:
                name = f"\\textbf{{{name}}}"
            rows.append([name, num(d.recall), num(d.fpr), num(d.f1), num(t.loc[m, "auroc_mean"]) if m in t.index else "--", dv, ds])
        table(GEN / "tab_comparaisons.tex", "lrrrrrr", ["Méthode", "Rappel", "FPR", "F1", "AUROC",
                                                        "$\\Delta$F1 vs Vanilla", "$\\Delta$F1 vs retenue"], rows)
        g = lambda m, k: vv.loc[m, k] if m in vv.index else float("nan")
        M["CompSelFone"], M["CompSelFPR"] = num(g(sel, "f1")), num(g(sel, "fpr"))
        M["CompDuaFone"], M["CompDuaBtroisFone"] = num(g("B2-DUA", "f1")), num(g("B2-DUA+B3", "f1"))
        M["CompStfpmFone"], M["CompStfpmBtroisFone"] = num(g("STFPM", "f1")), num(g("STFPM+B3", "f1"))
        M["CompStfpmAuroc"] = num(t.loc["STFPM", "auroc_mean"]) if "STFPM" in t.index else "--"
        M["CompSelAuroc"] = num(t.loc[sel, "auroc_mean"]) if sel in t.index else "--"
        M["CompDuaAuroc"] = num(t.loc["B2-DUA", "auroc_mean"]) if "B2-DUA" in t.index else "--"
        if vs is not None:
            for m, k in (("B2-DUA+B3", "CompDuaBtroisVsSel"), ("STFPM+B3", "CompStfpmBtroisVsSel")):
                e = vs.loc[m]
                M[k] = f"{signed(e[f'delta_f1_vs_{sel}'])} [{signed(e['delta_f1_ci_low'])} ; {signed(e['delta_f1_ci_high'])}]"

    # ---------------------------------------------------------------- nouvelles catégories (H10)
    e = R / "protocol_extra" / "summary" / "summary_overall.csv"
    M["ExtraDispo"] = "1" if e.exists() else "0"
    ex = study.get("extra_categories") or {}
    M["HdixVerdict"] = ex.get("H10", "pas encore calculé")
    if e.exists():
        o = pd.read_csv(e)
        o = o[o.role == "test"]
        keep = ["Vanilla", "B3", "B2-Instance Norm", "B2-Instance Norm+B3"]
        rows = [[tex(FR.get(m, m)), num(r.recall_mean), num(r.fpr_mean), num(r.f1_mean), num(r.auroc_mean)]
                for m in keep for r in o[o.method == m].itertuples()]
        table(GEN / "tab_extra.tex", "lrrrr", ["Méthode", "Rappel", "FPR", "F1", "AUROC"], rows)
        M["ExtraCats"] = ", ".join(cat(x) for x in ex.get("categories", []))
        ob = o.set_index("method")
        M["ExtraVanFPR"], M["ExtraSelFPR"] = num(ob.loc["Vanilla", "fpr_mean"]), num(ob.loc[sel, "fpr_mean"])
        M["ExtraSelFone"], M["ExtraBtroisFone"] = num(ob.loc[sel, "f1_mean"]), num(ob.loc["B3", "f1_mean"])
        M["ExtraVanFone"] = num(ob.loc["Vanilla", "f1_mean"])
        bx = pd.read_csv(R / "protocol_extra" / "summary" / "bootstrap_test_selected_vs_b3.csv").set_index("method").loc[sel]
        M["ExtraDeltaFone"], M["ExtraDeltaFoneLo"] = signed(bx.delta_f1_vs_B3), signed(bx.delta_f1_ci_low)
        M["ExtraDeltaFoneHi"], M["ExtraDeltaFPR"] = signed(bx.delta_f1_ci_high), signed(bx.delta_fpr_vs_B3)
        cx = pd.read_csv(R / "protocol_extra" / "summary" / "summary_by_category.csv").query("role == 'test'")
        M["ExtraWoodFPR"] = num(cx[(cx.category == "wood") & (cx.method == sel)].fpr_mean.iloc[0])
        rows = []
        for c in sorted(cx.category.unique()):
            g = cx[cx.category == c].set_index("method")
            rows.append([cat(c)] + [f"{num(g.loc[m, 'f1_mean'])} / {num(g.loc[m, 'fpr_mean'])}" if m in g.index else "--"
                                     for m in ["Vanilla", "B3", sel]])
        table(GEN / "tab_extra_cat.tex", "lrrr", ["Catégorie", "Vanilla (F1 / FPR)", "B3 (F1 / FPR)",
                                                  "B2-IN + B3 (F1 / FPR)"], rows)

    (GEN / "macros_suite.tex").write_text("".join(f"\\newcommand{{\\R{k}}}{{{v}}}\n" for k, v in M.items()),
                                          encoding="utf-8")
    print(f"✓ {len(M)} chiffres ; AD2={M['ADdeuxDispo']} comparaisons={M['CompDispo']} QR6={M['QRsixDispo']} "
          f"catégories={M['ExtraDispo']}")


if __name__ == "__main__":
    main()
