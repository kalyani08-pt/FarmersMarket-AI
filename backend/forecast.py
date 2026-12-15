import json
from pathlib import Path
from flask import Blueprint, jsonify
from auth import require_role

forecast_bp = Blueprint("forecast", __name__)
REPORT = Path(__file__).resolve().parents[1] / "ml/reports/lasalgaon.json"

@forecast_bp.get("/api/farmer/forecast")
@require_role("farmer")
def forecast():
    try:
        data = json.loads(REPORT.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return jsonify(success=False, error="Forecast report unavailable"), 503
    return jsonify(success=True, data=data)

