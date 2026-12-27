"""Choix du modèle selon MODEL_BACKEND (une seule ligne à changer pour passer au vrai)."""

from app import config


def protocol_available() -> bool:
    """Vrais modèles de l'étude disponibles : artefacts de la graine choisie et torch installé."""
    art = config.PROTOCOL_DIR / "artifacts" / f"seed_{config.PROTOCOL_SEED}"
    if not art.is_dir() or not any(art.glob("*.pt")):
        return False
    try:
        import torch  # noqa: F401
        import timm  # noqa: F401
    except ImportError:
        return False
    return True


def resolve_backend(backend: str | None = None) -> str:
    backend = (backend or config.MODEL_BACKEND).lower()
    if backend == "auto":
        return "protocol" if protocol_available() else "mock"
    return backend


def build_model(backend: str | None = None):
    backend = resolve_backend(backend)
    if backend == "mock":
        from app.models.mock import MockModel
        return MockModel()
    if backend == "patchcore":
        from app.models.patchcore_backend import PatchcoreModel
        return PatchcoreModel(config.CHECKPOINT_ROOT, config.CATEGORIES, config.SCORE_MODE)
    if backend == "protocol":
        from app.models.protocol_backend import ProtocolModel
        return ProtocolModel(config.PROTOCOL_DIR, config.PROTOCOL_SEED, config.CATEGORIES, config.REPO_ROOT,
                             config.PROTOCOL_SPLITS)
    raise ValueError(f"MODEL_BACKEND inconnu : {backend} (attendu : auto, mock, patchcore ou protocol)")
