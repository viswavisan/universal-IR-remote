"""
FastAPI ASGI Server
Hosts pcb_design_v2.html and saves/loads circuit models in models/xxxxx.json

Run with:
    python server.py
or:
    uvicorn server:app --reload
"""

import json
from pathlib import Path
from typing import Any, Dict, List
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

BASE_DIR = Path(__file__).resolve().parent
HTML_FILE = BASE_DIR / "pcb_design_v2.html"
MODELS_DIR = BASE_DIR / "models"
MODELS_DIR.mkdir(exist_ok=True)

app = FastAPI(title="ProtoBoard CAD Host")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
@app.get("/cad")
async def serve_cad():
    """Route that serves pcb_design_v2.html directly."""
    if not HTML_FILE.exists():
        raise HTTPException(status_code=404, detail="pcb_design_v2.html not found")
    return FileResponse(HTML_FILE, media_type="text/html")


def resolve_model_path(filename: str) -> Path:
    """Normalizes and restricts model filenames inside MODELS_DIR."""
    clean_name = Path(filename.strip()).name
    if not clean_name or clean_name in (".", ".."):
        raise HTTPException(status_code=400, detail="Invalid model filename")
    if not clean_name.lower().endswith(".json"):
        clean_name += ".json"
    return MODELS_DIR / clean_name


@app.get("/api/models")
async def list_models() -> List[str]:
    """Lists all JSON model files in the models/ directory."""
    return sorted(
        (f.name for f in MODELS_DIR.glob("*.json")),
        key=lambda name: (name != "circuit_default.json", name.lower()),
    )


@app.get("/api/models/{filename}")
@app.get("/models/{filename}")
async def get_model(filename: str):
    """Loads a circuit JSON model from the models/ directory."""
    file_path = resolve_model_path(filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Model '{file_path.name}' not found in models/")
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/models/{filename}")
@app.post("/models/{filename}")
async def save_model(filename: str, data: Dict[str, Any]):
    """Saves a circuit JSON model directly into models/xxxxx.json in the project folder."""
    file_path = resolve_model_path(filename)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return {"status": "success", "filename": file_path.name, "file": f"models/{file_path.name}"}


@app.delete("/api/models/{filename}")
async def delete_model(filename: str):
    """Deletes a saved circuit JSON model from the models/ directory."""
    file_path = resolve_model_path(filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Model '{file_path.name}' not found in models/")
    file_path.unlink()
    return {"status": "success", "deleted": file_path.name}


# Default aliases for CAD default project
@app.get("/api/circuit")
async def get_default_circuit():
    """Default endpoint to load circuit from models/circuit_default.json."""
    target = MODELS_DIR / "circuit_default.json"
    if not target.exists():
        raise HTTPException(status_code=404, detail="models/circuit_default.json not found")
    with open(target, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/circuit")
async def save_default_circuit(data: Dict[str, Any]):
    """Default endpoint to save circuit into models/circuit_default.json."""
    target = MODELS_DIR / "circuit_default.json"
    with open(target, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return {"status": "success", "file": "models/circuit_default.json"}


if __name__ == "__main__":
    import uvicorn
    print("\n" + "=" * 60)
    print("🚀 ProtoBoard CAD is running at: http://127.0.0.1:5000")
    print("📁 Models saved in:              models/xxxxx.json")
    print("=" * 60 + "\n")
    uvicorn.run("app:app", host="127.0.0.1", port=5000, reload=True)
