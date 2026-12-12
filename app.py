"""
FastAPI ASGI Server
Hosts protocad.html and saves/loads circuit models in models/xxxxx.json

Run with:
    python app.py
or:
    uvicorn app:app --reload
"""

import configparser
import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

BASE_DIR = Path(__file__).resolve().parent
HTML_FILE = BASE_DIR / "protocad.html"
PROPERTIES_FILE = BASE_DIR / "properties.ini"
DEFAULT_SNAPSHOT_COUNT = 10
def _read_ini_config() -> configparser.ConfigParser:
    cfg = configparser.ConfigParser()
    if PROPERTIES_FILE.exists():
        try:
            cfg.read(PROPERTIES_FILE, encoding="utf-8")
        except Exception:
            pass
    return cfg


def _resolve_cad_dir(raw_val: str, default_subdir: str) -> Path:
    """Resolves configured storage folder from properties.ini (else /home/opc on Linux or repo dir)."""
    val = (raw_val or "").strip()
    if val:
        candidate = Path(val).expanduser()
        target = candidate if (candidate.is_absolute() or val.startswith(("/", "\\"))) else (BASE_DIR / candidate)
    else:
        data_root = Path("/home/opc") if (os.name != "nt" and Path("/home/opc").is_dir()) else BASE_DIR
        target = data_root / default_subdir
    target = target.resolve()
    target.mkdir(parents=True, exist_ok=True)
    return target


def get_models_dir() -> Path:
    """Returns active models directory from properties.ini (with safe default fallback)."""
    cfg = _read_ini_config()
    raw = cfg.get("cad", "models_dir", fallback="")
    return _resolve_cad_dir(raw, "models")


def get_custom_dir() -> Path:
    """Returns active custom_components directory from properties.ini (with safe default fallback)."""
    cfg = _read_ini_config()
    raw = cfg.get("cad", "custom_dir", fallback="")
    return _resolve_cad_dir(raw, "custom_components")


MODELS_DIR = get_models_dir()
CUSTOM_DIR = get_custom_dir()

app = FastAPI(title="ProtoBoard CAD Host")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_git_version_info() -> Dict[str, str]:
    """Builds a version string from the latest git commit datetime."""
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%h|%cd", "--date=format:%Y.%m.%d-%H:%M"],
            cwd=BASE_DIR,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2,
        ).strip()
        if out and "|" in out:
            short_hash, commit_dt = out.split("|", 1)
            return {"version": f"v{commit_dt}", "commit": short_hash}
    except Exception:
        pass
    return {"version": "dev", "commit": ""}


def load_cad_config() -> Dict[str, Any]:
    """Reads CAD runtime settings from properties.ini with safe defaults."""
    cfg = _read_ini_config()
    snapshot_count = DEFAULT_SNAPSHOT_COUNT
    try:
        raw_count = cfg.getint("cad", "snapshot_count", fallback=DEFAULT_SNAPSHOT_COUNT)
        snapshot_count = max(1, raw_count)
    except Exception:
        snapshot_count = DEFAULT_SNAPSHOT_COUNT
    models_dir = get_models_dir()
    custom_dir = get_custom_dir()
    ver_info = get_git_version_info()
    return {
        "snapshot_count": snapshot_count,
        "version": ver_info["version"],
        "commit": ver_info["commit"],
        "models_dir": str(models_dir),
        "custom_dir": str(custom_dir),
    }


@app.get("/")
@app.get("/cad")
async def serve_cad():
    """Route that serves protocad.html directly."""
    if not HTML_FILE.exists():
        raise HTTPException(status_code=404, detail="protocad.html not found")
    return FileResponse(HTML_FILE, media_type="text/html")


@app.get("/api/config")
async def get_cad_config() -> Dict[str, Any]:
    """Returns runtime CAD settings loaded from properties.ini."""
    return load_cad_config()


def resolve_json_path(base_dir: Path, filename: str) -> Path:
    """Normalizes and restricts JSON filenames inside a target workspace folder."""
    clean_name = Path(filename.strip()).name
    if not clean_name or clean_name in (".", ".."):
        raise HTTPException(status_code=400, detail="Invalid filename")
    if not clean_name.lower().endswith(".json"):
        clean_name += ".json"
    return base_dir / clean_name


def resolve_model_path(filename: str) -> Path:
    """Normalizes and restricts model filenames inside the active models directory."""
    return resolve_json_path(get_models_dir(), filename)


@app.get("/api/models")
async def list_models() -> List[str]:
    """Lists all JSON model files in the configured models directory."""
    models_dir = get_models_dir()
    return sorted(
        (f.name for f in models_dir.glob("*.json")),
        key=lambda name: (name != "circuit_default.json", name.lower()),
    )


@app.get("/api/models/{filename}")
@app.get("/models/{filename}")
async def get_model(filename: str):
    """Loads a circuit JSON model from the configured models directory."""
    file_path = resolve_model_path(filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Model '{file_path.name}' not found in {file_path.parent}")
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/models/{filename}")
@app.post("/models/{filename}")
async def save_model(filename: str, data: Dict[str, Any]):
    """Saves a circuit JSON model into the configured models directory."""
    file_path = resolve_model_path(filename)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return {"status": "success", "filename": file_path.name, "file": str(file_path)}


@app.delete("/api/models/{filename}")
async def delete_model(filename: str):
    """Deletes a saved circuit JSON model from the configured models directory."""
    file_path = resolve_model_path(filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Model '{file_path.name}' not found in {file_path.parent}")
    file_path.unlink()
    return {"status": "success", "deleted": file_path.name}


@app.get("/api/custom_components")
async def list_custom_components() -> List[Dict[str, Any]]:
    """Lists saved reusable custom component/module JSON definitions in custom_components directory."""
    custom_dir = get_custom_dir()
    items: List[Dict[str, Any]] = []
    for f in sorted(custom_dir.glob("*.json"), key=lambda p: p.name.lower()):
        try:
            with open(f, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            items.append({
                "filename": f.name,
                "name": data.get("name", f.stem),
                "cols": data.get("cols", 1),
                "rows": data.get("rows", 1),
                "compCount": len(data.get("components", [])),
                "wireCount": len(data.get("wires", [])),
            })
        except Exception:
            continue
    return items


@app.get("/api/custom_components/{filename}")
async def get_custom_component(filename: str):
    """Loads a saved custom component JSON definition."""
    file_path = resolve_json_path(get_custom_dir(), filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Custom component '{file_path.name}' not found")
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/custom_components/{filename}")
async def save_custom_component(filename: str, data: Dict[str, Any]):
    """Saves a reusable custom component/module JSON definition in custom_components directory."""
    file_path = resolve_json_path(get_custom_dir(), filename)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return {"status": "success", "filename": file_path.name, "file": str(file_path)}


@app.delete("/api/custom_components/{filename}")
async def delete_custom_component(filename: str):
    """Deletes a saved custom component JSON file."""
    file_path = resolve_json_path(get_custom_dir(), filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Custom component '{file_path.name}' not found")
    file_path.unlink()
    return {"status": "success", "deleted": file_path.name}


# Default aliases for CAD default project
@app.get("/api/circuit")
async def get_default_circuit():
    """Default endpoint to load circuit from circuit_default.json in the active models directory."""
    target = get_models_dir() / "circuit_default.json"
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"{target} not found")
    with open(target, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/circuit")
async def save_default_circuit(data: Dict[str, Any]):
    """Default endpoint to save circuit into circuit_default.json in the active models directory."""
    target = get_models_dir() / "circuit_default.json"
    with open(target, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return {"status": "success", "file": str(target)}


if __name__ == "__main__":
    import uvicorn
    print("\n" + "=" * 60)
    print("🚀 ProtoBoard CAD is running at: http://127.0.0.1:5000")
    print(f"📁 Models saved in:              {get_models_dir()}")
    print(f"🧩 Custom components saved in:   {get_custom_dir()}")
    print("=" * 60 + "\n")
    uvicorn.run("app:app", host="127.0.0.1", port=5000, reload=True)
