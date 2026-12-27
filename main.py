
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from uuid import uuid4
import shutil
import json

app = FastAPI(title="BK Virtual Mall AI Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)

BASE_DIR = Path("bk_storage")
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

jobs = {}


@app.get("/")
def home():
    return {
        "system": "BK AI Reconstruction Server",
        "status": "online",
        "engine": "not_connected"
    }


@app.get("/api/health")
def health():
    return {
        "server": "online",
        "reconstruction_engine": "not_connected"
    }


@app.post("/api/reconstruction/create")
async def create_reconstruction(
    shopName: str = Form(...),
    projectId: str = Form(...),
    shopMedia: list[UploadFile] = File(...),
    productPhotos: list[UploadFile] = File(default=[]),
    productModels: list[UploadFile] = File(default=[])
):

    if not shopMedia:
        raise HTTPException(
            status_code=400,
            detail="Shop photos or videos are required."
        )

    server_id = str(uuid4())
    project_folder = UPLOAD_DIR / server_id
    project_folder.mkdir(parents=True, exist_ok=True)

    saved_files = []

    all_files = (
        [("shopMedia", f) for f in shopMedia]
        + [("productPhotos", f) for f in productPhotos]
        + [("productModels", f) for f in productModels]
    )

    try:
        for category, uploaded_file in all_files:

            safe_name = Path(uploaded_file.filename).name
            file_name = str(uuid4()) + "_" + safe_name
            destination = project_folder / file_name

            with destination.open("wb") as buffer:
                shutil.copyfileobj(uploaded_file.file, buffer)

            saved_files.append({
                "category": category,
                "filename": safe_name,
                "stored_as": file_name
            })

        jobs[server_id] = {
            "projectId": projectId,
            "shopName": shopName,
            "status": "received_waiting_for_engine",
            "engine": "not_connected",
            "files": saved_files
        }

        with (project_folder / "project.json").open("w") as f:
            json.dump(jobs[server_id], f, indent=2)

        return {
            "success": True,
            "projectId": server_id,
            "status": "received_waiting_for_engine",
            "message": "Media received. Reconstruction engine is not connected yet."
        }

    except Exception as error:
        shutil.rmtree(project_folder, ignore_errors=True)
        raise HTTPException(status_code=500, detail=str(error))


@app.get("/api/reconstruction/status/{project_id}")
def reconstruction_status(project_id: str):

    if project_id not in jobs:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    return jobs[project_id]
