"""QR6 (anomalies logiques, flou, perspective), tests appariés et QR4 à n = 0 : tout passe par l'analyse habituelle."""

import json

import numpy as np
import pandas as pd
import pytest
import yaml

from src.protocol import analyze_protocol, latency_cpu, run_protocol
from src.protocol.analyze_protocol import paired_tests, qr6_shifts, recall_by_defect
from src.protocol.config import load_config
from src.protocol.data import apply_geometry_mask, apply_shift_rgb
from tests.protocol.fake_mvtec import make_fake_mvtec


def test_blur_and_perspective_keep_size_and_type():
    rng = np.random.default_rng(0)
    img = rng.integers(0, 256, (64, 64, 3), dtype=np.uint8)
    for shift in ("blur", "perspective"):
        prev = 0.0
        for sev in (1, 2, 3):
            out = apply_shift_rgb(img, shift, sev)
            assert out.shape == img.shape and out.dtype == np.uint8
            diff = float(np.abs(out.astype(int) - img).mean())
            assert diff > 0 and diff >= prev - 1.0     # plus l'intensité monte, plus l'image s'éloigne
            prev = diff


def test_perspective_moves_the_mask_with_the_image_and_blur_does_not():
    m = np.zeros((64, 64), bool)
    m[2:12, 2:12] = True
    assert apply_geometry_mask(m, "blur", 3).sum() == m.sum()
    assert apply_geometry_mask(m, "brightness", 3).sum() == m.sum()
    moved = apply_geometry_mask(m, "perspective", 3)
    assert moved.dtype == bool and moved.sum() != m.sum()


def test_paired_tests_find_a_clear_gain_and_apply_holm():
    rows = []
    for seed in (1, 2):
        for cat in ("a", "b"):
            for k in range(4):
                key = {"seed": seed, "category": cat, "condition": f"c{k}", "shifted": True, "role": "test"}
                rows.append({**key, "method": "A", "f1": 0.9 + 0.01 * k})
                rows.append({**key, "method": "B", "f1": 0.8 + 0.01 * k})
    blocks = pd.DataFrame(rows)
    t = paired_tests(blocks, [("A", "B", "f1"), ("B", "A", "f1")])
    assert len(t) == 2 and (t.n_blocks == 16).all()
    a = t[t.method == "A"].iloc[0]
    assert a.mean_diff == pytest.approx(0.1) and a.share_better == 1.0 and a.p_value < 0.01
    assert (t.p_holm >= t.p_value).all()


def test_recall_by_defect_flags_logical_anomalies():
    imgs = pd.DataFrame([
        {"method": "M", "role": "test", "category": "metal_nut", "defect_type": "flip", "label": 1,
         "predicted_defect": p, "condition": c, "seed": 42}
        for p, c in [(1, "clean"), (0, "shading_s1"), (1, "shading_s3")]] + [
        {"method": "M", "role": "test", "category": "metal_nut", "defect_type": "good", "label": 0,
         "predicted_defect": 0, "condition": "shading_s1", "seed": 42}])
    d = recall_by_defect(imgs, ["M"])
    assert set(d.defect_type) == {"flip"} and d.logical.all()
    assert d.set_index("lighting").recall.to_dict() == {"origine": 1.0, "modifié": 0.5}


def test_qr6_is_none_until_computed(tmp_path):
    assert qr6_shifts(tmp_path / "protocol_qr6", 0.1) is None


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("qr6")
    root = make_fake_mvtec(tmp / "mvtec", n_train=24, n_test_good=8, n_test_bad=8, size=64)
    base = {"data.root": str(root), "data.categories": ["screw"], "data.image_size": 64,
            "splits.out_dir": str(tmp / "splits"), "splits.seeds": [42],
            "shifts.names": ["brightness", "shading"], "shifts.severities": [1, 3],
            "patchcore.backbone": "resnet18", "patchcore.pretrained": False, "patchcore.coreset_projection_dim": 16,
            "patchcore.map_sigma": 1, "decision.alpha": 0.2, "decision.n_curve": [0, 3, 5], "decision.n_curve_draws": 3,
            "statistics.bootstrap": 20, "costs.latency_warmup": 1, "costs.latency_repeats": 2}
    cfg_path = tmp / "cfg.yaml"
    cfg_path.write_text(yaml.safe_dump(load_config(None, {**base, "output.dir": str(tmp / "protocol")})))
    run_protocol.main(["--config", str(cfg_path), "--device", "cpu", "--artifacts"])
    latency_cpu.main(["--data-root", str(root), "--protocol-dir", str(tmp / "protocol"), "--splits", str(tmp / "splits"),
                      "--categories", "screw", "--warmup", "1", "--repeats", "2"])
    run_protocol.main(["--config", str(cfg_path), "--device", "cpu", "--shifts", "blur", "perspective",
                       "--variants", "instance_norm", "--b1-variants", "--out", str(tmp / "protocol_qr6")])
    analyze_protocol.main(["--config", str(cfg_path), "--results", str(tmp / "protocol_qr6")])
    run_protocol.main(["--config", str(cfg_path), "--device", "cpu", "--variants", "instance_norm", "--b1-variants",
                       "--out", str(tmp / "protocol_extra")])
    analyze_protocol.main(["--config", str(cfg_path), "--results", str(tmp / "protocol_extra"),
                           "--fixed-method", "B2-Instance Norm+B3"])
    analyze_protocol.main(["--config", str(cfg_path), "--results", str(tmp / "protocol")])
    return tmp


def test_qr6_run_only_holds_the_new_shifts(runs):
    s = pd.read_csv(runs / "protocol_qr6" / "scores.csv.gz")
    assert set(s["shift"]) - {"none"} == {"blur", "perspective"}
    assert set(s.variant) == {"vanilla", "instance_norm"}


def test_main_report_gets_the_new_sections(runs):
    out = runs / "protocol" / "summary"
    report = (out / "REPORT.md").read_text()
    for title in ["3 bis. Tests appariés", "3 ter. QR3", "15. QR6 (1/2)", "16. QR6 (2/2)"]:
        assert title in report, title
    assert "Pas encore calculé" not in report         # le calcul QR6 existe, ses chiffres sont repris
    qr4 = pd.read_csv(out / "qr4_calibration_size.csv")
    assert 0 in set(qr4.n) and "n_categories" in qr4
    assert "paired_tests" in json.loads((out / "study_summary.json").read_text())
    assert (out / "paired_tests.csv").exists() and (out / "recall_by_defect.csv").exists()


def test_cpu_latency_goes_into_the_cost_table(runs):
    cpu = pd.read_csv(runs / "protocol" / "costs_cpu.csv")
    assert set(cpu.variant) >= {"vanilla", "instance_norm"} and (cpu.latency_cpu_p50_ms > 0).all()
    costs = pd.read_csv(runs / "protocol" / "summary" / "summary_costs.csv")
    assert costs.set_index("variant").loc["vanilla", "latency_cpu_p50_ms"] > 0
    assert "Latence processeur p50" in (runs / "protocol" / "summary" / "REPORT.md").read_text()


def test_extra_categories_use_the_fixed_method_and_feed_section_17(runs):
    extra = json.loads((runs / "protocol_extra" / "summary" / "study_summary.json").read_text())
    assert extra["selected_method"] == "B2-Instance Norm+B3"
    report = (runs / "protocol" / "summary" / "REPORT.md").read_text()
    sec = report[report.index("## 17."):report.index("## Limites")]
    assert "H10 :" in sec and "Pas encore calculé" not in sec
    main = json.loads((runs / "protocol" / "summary" / "study_summary.json").read_text())
    assert main["extra_categories"]["H10"] in {"réfutée", "non réfutée"}
