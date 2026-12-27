import base64

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.core.lighting import apply_lighting_shift
from app.models.examples import draw_part


def png_bytes(rgb: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    assert ok
    return buf.tobytes()


def normal_image(seed: int = 1) -> np.ndarray:
    return draw_part("screw", False, seed)


def defect_image(seed: int = 1) -> np.ndarray:
    return draw_part("screw", True, seed)


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(backend="mock", state_dir=tmp_path))


def post_predict(client, img, **form):
    data = {"category": "screw", **form}
    return client.post("/predict", data=data,
                       files={"image": ("x.png", png_bytes(img), "image/png")})


# ------------------------------------------------------------------ /health
def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["model_loaded"] is True
    assert body["model_backend"] == "mock"


# ------------------------------------------------------------------ /predict
def test_predict_output_contract(client):
    r = post_predict(client, normal_image())
    assert r.status_code == 200
    body = r.json()
    for key in ("score", "threshold", "decision", "anomaly_map", "inference_time_ms",
                "model_version", "threshold_source"):
        assert key in body
    assert body["decision"] in ("normal", "anomaly")
    assert body["threshold_source"] == "default"
    heat = cv2.imdecode(np.frombuffer(base64.b64decode(body["anomaly_map"]), np.uint8),
                        cv2.IMREAD_COLOR)
    assert heat.shape[:2] == normal_image().shape[:2]


def test_predict_is_deterministic(client):
    a = post_predict(client, normal_image()).json()["score"]
    b = post_predict(client, normal_image()).json()["score"]
    assert a == b


def test_mock_scores_defect_higher_than_normal(client):
    normal = post_predict(client, normal_image()).json()
    defect = post_predict(client, defect_image()).json()
    assert defect["score"] > normal["score"]
    assert normal["decision"] == "normal" and defect["decision"] == "anomaly"


def test_predict_with_lighting_shift_returns_processed_image(client):
    r = post_predict(client, normal_image(), shift="brightness", severity="3")
    body = r.json()
    assert r.status_code == 200
    assert body["applied_shift"] == "brightness" and body["applied_severity"] == 3
    assert body["processed_image"]


@pytest.mark.parametrize("form,code", [
    ({"category": "banana"}, 422),
    ({"method": "magic"}, 422),
    ({"shift": "fog"}, 422),
    ({"shift": "gamma", "severity": "7"}, 422),
])
def test_predict_rejects_bad_parameters(client, form, code):
    assert post_predict(client, normal_image(), **form).status_code == code


def test_predict_rejects_non_image(client):
    r = client.post("/predict", data={"category": "screw"},
                    files={"image": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 400


def test_predict_rejects_empty_file(client):
    r = client.post("/predict", data={"category": "screw"},
                    files={"image": ("empty.png", b"", "image/png")})
    assert r.status_code == 400


def test_predict_requires_image(client):
    assert client.post("/predict", data={"category": "screw"}).status_code == 422


# ------------------------------------------------------------------ /calibrate
def calib_files(n, start=500):
    return [("images", (f"n{i}.png", png_bytes(normal_image(start + i)), "image/png"))
            for i in range(n)]


def test_calibrate_updates_threshold(client):
    r = client.post("/calibrate", data={"category": "screw", "alpha": "0.1",
                                        "shift": "brightness", "severity": "2"},
                    files=calib_files(20))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["n_images"] == 20
    assert body["previous_threshold"] == 0.5
    assert body["scores_min"] <= body["new_threshold"] <= body["scores_max"]
    # règle conforme montrée dans l'interface : la limite est le k-ième plus petit score, k = ceil(21 × 0,9) = 19
    assert body["rank"] == 19 and len(body["scores"]) == 20 and body["scores"] == sorted(body["scores"])
    assert body["scores"][body["rank"] - 1] == body["new_threshold"]

    pred = post_predict(client, normal_image()).json()
    assert pred["threshold_source"] == "calibrated"
    assert pred["threshold"] == body["new_threshold"]


def test_calibration_reduces_false_alarms_under_lighting_shift(client):
    """Scénario de la démo : sous un éclairage sombre, le seuil par défaut déclenche
    de fausses alertes ; après /calibrate sur d'autres images normales, elles baissent."""
    shift = {"shift": "color_temperature", "severity": "2"}
    test_ids = range(100, 120)
    before = sum(post_predict(client, normal_image(i), **shift).json()["decision"] == "anomaly"
                 for i in test_ids)
    client.post("/calibrate", data={"category": "screw", "alpha": "0.1", **shift},
                files=calib_files(20))
    after = sum(post_predict(client, normal_image(i), **shift).json()["decision"] == "anomaly"
                for i in test_ids)
    assert before >= 15 and after <= 5


def test_lightshift_method_is_more_robust_than_baseline(client):
    """Mode démo : la normalisation par canal (idée B2) évite la fausse alerte sous lumière jaune."""
    shift = {"shift": "color_temperature", "severity": "2"}
    base = post_predict(client, normal_image(3), **shift).json()
    light = post_predict(client, normal_image(3), method="lightshift", **shift).json()
    assert base["decision"] == "anomaly" and light["decision"] == "normal"


def test_example_endpoint_returns_png(client):
    r = client.get("/examples/transistor", params={"kind": "bad", "seed": 4})
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert client.get("/examples/transistor", params={"kind": "weird"}).status_code == 422


def test_interface_is_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "LightShift" in r.text


def test_calibrate_rejects_too_few_images(client):
    r = client.post("/calibrate", data={"category": "screw", "alpha": "0.05"},
                    files=calib_files(10))
    assert r.status_code == 422
    assert "19" in r.json()["detail"]


def test_calibrate_rejects_bad_alpha(client):
    r = client.post("/calibrate", data={"category": "screw", "alpha": "1.5"},
                    files=calib_files(10))
    assert r.status_code == 422


def test_calibration_is_per_category_and_resettable(client):
    client.post("/calibrate", data={"category": "screw", "alpha": "0.1"}, files=calib_files(10))
    other = client.post("/predict", data={"category": "metal_nut"},
                        files={"image": ("x.png", png_bytes(normal_image()), "image/png")}).json()
    assert other["threshold_source"] == "default"

    r = client.delete("/calibrate/screw")
    assert r.status_code == 200 and r.json()["reset"] is True
    assert post_predict(client, normal_image()).json()["threshold_source"] == "default"


def test_calibration_persists_across_restart(tmp_path):
    c1 = TestClient(create_app(backend="mock", state_dir=tmp_path))
    c1.post("/calibrate", data={"category": "screw", "alpha": "0.1"}, files=calib_files(10))
    c2 = TestClient(create_app(backend="mock", state_dir=tmp_path))
    assert post_predict(c2, normal_image()).json()["threshold_source"] == "calibrated"


# ------------------------------------------------------------------ /metrics
def test_metrics_counts_requests(client):
    post_predict(client, normal_image())
    post_predict(client, defect_image())
    m = client.get("/metrics").json()
    assert m["predict_requests"] == 2
    assert m["decisions"] == {"normal": 1, "anomaly": 1}
    assert "baseline:screw" in m["thresholds"]


# ------------------------------------------------------------------ backend patchcore
def test_patchcore_backend_without_checkpoints_is_degraded(tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.CHECKPOINT_ROOT", tmp_path / "missing")
    c = TestClient(create_app(backend="patchcore", state_dir=tmp_path))
    assert c.get("/health").json()["status"] == "degraded"
    assert post_predict(c, normal_image()).status_code == 503


# ------------------------------------------------------------------ /drift
def test_drift_returns_16_conditions_per_method(client):
    r = client.post("/drift", data={"category": "screw"},
                    files={"image": ("x.png", png_bytes(normal_image()), "image/png")})
    assert r.status_code == 200, r.text
    series = {s["method"]: s for s in r.json()["series"]}
    assert set(series) == {"baseline", "b3", "lightshift"}
    for s in series.values():
        assert len(s["points"]) == 16
        assert s["points"][0]["shift"] is None and s["points"][0]["severity"] is None
        assert s["error"] is None
    base = series["baseline"]["points"]
    # Sous lumière normale, la pièce saine est conforme ; sous lumière jaune forte, fausse alerte.
    assert base[0]["alert"] is False
    yellow3 = next(p for p in base if p["shift"] == "color_temperature" and p["severity"] == 3)
    assert yellow3["alert"] is True


def test_drift_uses_calibrated_threshold(client):
    client.post("/calibrate", data={"category": "screw", "alpha": "0.1"}, files=calib_files(10))
    r = client.post("/drift", data={"category": "screw"},
                    files={"image": ("x.png", png_bytes(normal_image()), "image/png")}).json()
    base = next(s for s in r["series"] if s["method"] == "baseline")
    assert base["threshold_source"] == "calibrated"


def test_metrics_latency_percentiles(client):
    assert client.get("/metrics").json()["latency_ms"]["p95"] is None
    for i in range(5):
        post_predict(client, normal_image(i))
    lat = client.get("/metrics").json()["latency_ms"]
    assert lat["window"] == 5 and 0 < lat["p50"] <= lat["p95"]



# ------------------------------------------------------------------ méthodes : chacune exécute son traitement
def test_b3_threshold_is_recomputed_for_the_current_lighting(client):
    clean = post_predict(client, normal_image(), method="b3").json()
    yellow = post_predict(client, normal_image(), method="b3", shift="color_temperature", severity="3").json()
    assert clean["threshold_source"] == yellow["threshold_source"] == "auto"
    assert yellow["threshold"] > clean["threshold"]


def test_b3_removes_false_alarm_that_baseline_raises(client):
    shift = {"shift": "color_temperature", "severity": "2"}
    base = post_predict(client, normal_image(3), **shift).json()
    b3 = post_predict(client, normal_image(3), method="b3", **shift).json()
    assert base["score"] == b3["score"]                      # même modèle : seule la limite change
    assert base["decision"] == "anomaly" and b3["decision"] == "normal"


def test_b3_still_detects_defect_under_shift(client):
    r = post_predict(client, defect_image(2), method="b3", shift="brightness", severity="2").json()
    assert r["decision"] == "anomaly"


def test_drift_points_carry_their_own_threshold(client):
    r = client.post("/drift", data={"category": "screw"},
                    files={"image": ("x.png", png_bytes(normal_image()), "image/png")}).json()
    b3 = next(s for s in r["series"] if s["method"] == "b3")
    thresholds = {p["threshold"] for p in b3["points"]}
    assert len(thresholds) > 1
    for p in b3["points"]:
        assert p["ratio"] == pytest.approx(p["score"] / p["threshold"], rel=1e-4)
        assert p["alert"] == (p["ratio"] > 1)


def test_study_endpoint_without_results(client, monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.PROTOCOL_DIR", tmp_path / "absent")
    r = client.get("/study")
    assert r.status_code == 404 and "notebook" in r.json()["detail"]


def test_preview_gives_one_thumbnail_per_lighting(client):
    import base64
    import cv2
    import numpy as np
    img = np.full((300, 300, 3), 160, np.uint8)
    ok, png = cv2.imencode(".png", img)
    r = client.post("/preview", files={"image": ("p.png", png.tobytes(), "image/png")}, data={"severity": "3", "size": "96"})
    assert r.status_code == 200
    prev = r.json()["previews"]
    assert set(prev) == {"normal", "brightness", "contrast", "gamma", "color_temperature", "shading"}
    thumbs = {k: cv2.imdecode(np.frombuffer(base64.b64decode(v), np.uint8), cv2.IMREAD_COLOR) for k, v in prev.items()}
    assert all(t.shape == (96, 96, 3) for t in thumbs.values())
    assert thumbs["brightness"].mean() < thumbs["normal"].mean()          # « plus sombre » est bien plus sombre
    assert client.post("/preview", files={"image": ("p.png", png.tobytes(), "image/png")}, data={"severity": "9"}).status_code == 422


def test_study_files_are_served_from_an_allowlist_only(client, tmp_path, monkeypatch):
    prot = tmp_path / "protocol"
    (prot / "summary").mkdir(parents=True)
    (prot / "summary" / "summary_costs.csv").write_text("variant,latency_p50_ms\nvanilla,38.1\n", encoding="utf-8")
    monkeypatch.setattr("app.config.PROTOCOL_DIR", prot)
    r = client.get("/study/file/costs")
    assert r.status_code == 200 and r.text.startswith("variant,") and r.headers["content-type"].startswith("text/csv")
    assert client.get("/study/file/pixel").status_code == 404                   # fichier absent
    for bad in ["../../app/config.py", "summary%2Fsummary_costs.csv", "REPORT"]:  # hors de la liste
        assert client.get(f"/study/file/{bad}").status_code == 404



def test_study_tab_files_for_paired_tests_and_qr6_are_allowlisted(client, tmp_path, monkeypatch):
    prot = tmp_path / "protocol"
    (prot / "summary").mkdir(parents=True)
    for f in ["paired_tests.csv", "recall_by_defect.csv"]:
        (prot / "summary" / f).write_text("a,b\n1,2\n", encoding="utf-8")
    monkeypatch.setattr("app.config.PROTOCOL_DIR", prot)
    assert client.get("/study/file/paired_tests").status_code == 200
    assert client.get("/study/file/recall_by_defect").status_code == 200
    assert client.get("/study/file/nope").status_code == 404


# ------------------------------------------------------------------ /history
def test_history_groups_methods_counts_errors_and_records_the_calibration(client, tmp_path):
    good, bad = normal_image(3), defect_image(3)
    for m in ("baseline", "b3"):
        assert post_predict(client, good, method=m, shift="brightness", severity="3", inspection_id="p1",
                            truth="normal").status_code == 200
        assert post_predict(client, bad, method=m, inspection_id="p2", truth="anomaly").status_code == 200
    h = client.get("/history").json()
    assert h["total_predictions"] == 4 and [i["id"] for i in h["inspections"]] == ["p2", "p1"]
    p1 = h["inspections"][1]
    assert p1["lighting"] == "brightness" and p1["severity"] == "3" and p1["truth"] == "normal"
    assert set(p1["methods"]) == {"baseline", "b3"}
    s = {r["method"]: r for r in h["summary"]}
    assert s["baseline"]["known_good"] == 1 and s["baseline"]["known_bad"] == 1
    assert s["baseline"]["false_alarms"] == int(p1["methods"]["baseline"]["decision"] == "anomaly")

    # une recalibration est tracée sur les inspections suivantes
    files = [("images", (f"g{i}.png", png_bytes(normal_image(i)), "image/png")) for i in range(20, 40)]
    assert client.post("/calibrate", data={"category": "screw", "method": "baseline", "alpha": "0.1"},
                       files=files).status_code == 200
    post_predict(client, good, method="baseline", inspection_id="p3", truth="normal")
    last = client.get("/history?limit=1").json()["inspections"][0]["methods"]["baseline"]
    assert last["threshold_source"] == "calibrated" and last["calibrated_at"]

    # persistance, export et remise à zéro
    from app.api.main import create_app
    again = TestClient(create_app(backend="mock", state_dir=tmp_path))
    assert again.get("/history").json()["total_predictions"] == 5
    csv_text = client.get("/history/export.csv").text
    assert csv_text.startswith("time,inspection_id,") and csv_text.count("\n") == 6
    assert client.delete("/history").json()["removed"] == 5
    assert client.get("/history").json()["total_predictions"] == 0
    assert post_predict(client, good, truth="peut-etre").status_code == 422


def test_auto_backend_uses_real_models_only_when_their_artifacts_exist(tmp_path, monkeypatch):
    from app import config
    from app.models import registry
    monkeypatch.setattr(config, "PROTOCOL_DIR", tmp_path / "protocol")
    assert registry.resolve_backend("auto") == "mock"            # pas d'artefacts -> démonstration
    art = tmp_path / "protocol" / "artifacts" / f"seed_{config.PROTOCOL_SEED}"
    art.mkdir(parents=True)
    (art / "screw.pt").write_bytes(b"")
    pytest.importorskip("torch"); pytest.importorskip("timm")
    assert registry.resolve_backend("auto") == "protocol"
    assert registry.resolve_backend("mock") == "mock"
