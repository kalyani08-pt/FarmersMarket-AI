"""Single-origin production entry point."""
from pathlib import Path
from flask import send_from_directory
from app import app

DIST = Path(__file__).resolve().parents[1]/"frontend/dist"

@app.get("/")
def homepage():
    return send_from_directory(DIST,"index.html",max_age=0)

@app.get("/assets/<path:asset>")
def web_asset(asset):
    return send_from_directory(DIST/"assets",asset,max_age=31536000)
