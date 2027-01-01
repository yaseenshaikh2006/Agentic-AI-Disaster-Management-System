import json
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from app.agents.prediction import calculate_hazard_risk, TelemetryInput

router = APIRouter(prefix="/api/historical", tags=["Historical Replay"])

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "mumbai_weather_2012_2026.json"

_CACHE = None

def _load_data():
    global _CACHE
    if _CACHE is None:
        if not DATA_FILE.exists():
            raise HTTPException(
                status_code=500,
                detail="Historical dataset not found. Run scripts/fetch_historical_data.py first."
            )
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            _CACHE = json.load(f)
    return _CACHE

@router.get("/dates")
def get_available_range():
    data = _load_data()
    return data.get("metadata", {})

@router.get("/replay")
def replay_date(date: str = Query(..., description="Date in YYYY-MM-DD format (2012-01-01 to 2026-12-31)")):
    data = _load_data()
    zones = data.get("zones", {})
    results = []

    for zone_id, payload in zones.items():
        meta = payload["meta"]
        daily = payload["daily"]
        match = next((r for r in daily if r["date"] == date), None)
        if not match:
            continue

        precip_mm = float(match.get("precipitation_mm", 0.0))
        wind_kmh = float(match.get("wind_speed_kmh", 0.0))
        temp_max_c = float(match.get("temp_max_c", 0.0))

        # Estimate hydrological inputs consistent with live telemetry
        water_dev_m = min(0.05 * precip_mm, 2.5)
        soil_sat = min(meta.get("base_sat", 0.5) + 0.005 * precip_mm, 1.0)

        telemetry = TelemetryInput(
            zone_id=zone_id,
            precipitation_mm_hr=precip_mm,
            water_level_deviation_m=water_dev_m,
            soil_saturation_index=soil_sat,
            population_density_sq_km=meta.get("pop_density", 20000),
        )
        assessment = calculate_hazard_risk(telemetry)

        # Tag secondary extreme weather hazards (wind/heatwave)
        hazards = []
        if precip_mm >= 65.0:
            hazards.append("Extreme Rainfall / Cloudburst")
        if wind_kmh >= 60.0:
            hazards.append("Severe Storm / High Winds")
        if temp_max_c >= 38.0:
            hazards.append("Heatwave Advisory")

        results.append({
            "zone_id": zone_id,
            "name": meta["name"],
            "lat": meta["lat"],
            "lon": meta["lon"],
            "date": date,
            "metrics": {
                "precipitation_mm": precip_mm,
                "wind_speed_kmh": wind_kmh,
                "temp_max_c": temp_max_c,
            },
            "risk_score": assessment.risk_score,
            "hazard_level": assessment.hazard_level,
            "evacuation_recommended": assessment.evacuation_recommended,
            "danger_radius_km": assessment.danger_radius_km,
            "alert_message": assessment.alert_message,
            "extreme_tags": hazards,
        })

    if not results:
        raise HTTPException(status_code=404, detail=f"No weather records found for date: {date}")

    # Sort highest risk first
    results.sort(key=lambda x: x["risk_score"], reverse=True)
    return {"date": date, "zones_evaluated": len(results), "results": results}

@router.get("/extreme-events")
def get_extreme_events(
    year: Optional[int] = Query(None, description="Optional year filter (2012-2026)"),
    min_rain_mm: float = Query(100.0, description="Minimum daily rainfall threshold in mm"),
    limit: int = Query(15, ge=1, le=50)
):
    data = _load_data()
    zones = data.get("zones", {})
    by_date = {}

    for zone_id, payload in zones.items():
        for rec in payload["daily"]:
            d = rec["date"]
            if year and not d.startswith(f"{year}-"):
                continue
            rain = float(rec.get("precipitation_mm", 0.0))
            wind = float(rec.get("wind_speed_kmh", 0.0))
            temp = float(rec.get("temp_max_c", 0.0))

            if rain >= min_rain_mm or wind >= 65.0 or temp >= 39.0:
                if d not in by_date or rain > by_date[d]["peak_rain_mm"]:
                    by_date[d] = {
                        "date": d,
                        "peak_zone": payload["meta"]["name"],
                        "peak_rain_mm": rain,
                        "peak_wind_kmh": wind,
                        "peak_temp_c": temp,
                    }

    events = sorted(by_date.values(), key=lambda x: x["peak_rain_mm"], reverse=True)[:limit]
    return {"count": len(events), "events": events}
