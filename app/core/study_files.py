"""Fichiers de résultats lus par l'onglet « Résultats de l'étude » de l'interface.

Seuls les fichiers listés ici sont servis (pas de chemin libre). Tous sont produits par les scripts du
protocole : aucun chiffre n'est écrit à la main dans l'interface.
"""

from pathlib import Path

from app import config

# nom -> (dossier de base, chemin relatif)
FILES = {
    "by_category": ("protocol", "summary/summary_by_category.csv"),
    "by_shift": ("protocol", "summary/summary_by_shift.csv"),
    "pixel": ("protocol", "summary/summary_pixel.csv"),
    "costs": ("protocol", "summary/summary_costs.csv"),
    "qr4": ("protocol", "summary/qr4_calibration_size.csv"),
    "reproduction": ("protocol", "summary/reproduction_patchcore.csv"),
    "ablations": ("protocol", "ablations/ablations_toutes_categories.csv"),
    "verification_app": ("protocol", "verification_app/verification_app.csv"),
    "fig_recall_vs_fpr": ("protocol", "summary/fig_recall_vs_fpr.png"),
    "fig_f1_by_shift": ("protocol", "summary/fig_f1_by_shift.png"),
    "fig_qr4": ("protocol", "summary/fig_qr4_calibration_size.png"),
    "paired_tests": ("protocol", "summary/paired_tests.csv"),
    "recall_by_defect": ("protocol", "summary/recall_by_defect.csv"),
    "qr6_by_shift": ("results", "protocol_qr6/summary/summary_by_shift.csv"),
    "qr6_clean": ("results", "protocol_qr6/summary/summary_clean.csv"),
    "comparaisons": ("results", "comparaisons/bootstrap_vs_vanilla.csv"),
    "extra_by_category": ("results", "protocol_extra/summary/summary_by_category.csv"),
    "comparaisons_auroc": ("results", "comparaisons/comparaisons_test.csv"),
    "ad2_bootstrap": ("results", "mvtec_ad2/bootstrap.csv"),
    "ad2_metrics": ("results", "mvtec_ad2/metrics.csv"),
}


def path_of(name: str) -> Path | None:
    if name not in FILES:
        return None
    base, rel = FILES[name]
    root = config.PROTOCOL_DIR if base == "protocol" else config.REPO_ROOT / "results"
    p = root / rel
    return p if p.is_file() else None
