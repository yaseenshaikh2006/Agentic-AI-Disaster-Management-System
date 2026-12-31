import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.agents.prediction import calculate_hazard_risk, TelemetryInput
from app.agents.triage import assess_incident

client = TestClient(app)

# ==========================================
# 1. HEALTH & SERVER TESTS
# ==========================================
def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data.get("status") in ["online", "healthy", "ok", "operational"]
    assert "agents" in data

# ==========================================
# 2. PREDICTION MODEL UNIT TESTS (AGENT 1)
# ==========================================
def test_hazard_model_critical():
    telemetry = TelemetryInput(
        zone_id="ZONE-KURLA-MITHI",
        precipitation_mm_hr=92.4,
        water_level_deviation_m=1.9,
        soil_saturation_index=0.91,
        population_density_sq_km=28000,
    )
    res = calculate_hazard_risk(telemetry)
    assert res.hazard_level == "CRITICAL"
    assert res.evacuation_recommended is True
    assert res.risk_score >= 0.75

def test_hazard_model_normal():
    telemetry = TelemetryInput(
        zone_id="ZONE-BORIVALI-NP",
        precipitation_mm_hr=1.5,
        water_level_deviation_m=0.1,
        soil_saturation_index=0.35,
        population_density_sq_km=17000,
    )
    res = calculate_hazard_risk(telemetry)
    assert res.hazard_level == "NORMAL"
    assert res.evacuation_recommended is False
    assert res.risk_score < 0.30

def test_hazard_model_clamping():
    extreme = TelemetryInput(
        zone_id="TEST-EXTREME",
        precipitation_mm_hr=500.0,
        water_level_deviation_m=10.0,
        soil_saturation_index=2.5,
        population_density_sq_km=20000,
    )
    res = calculate_hazard_risk(extreme)
    assert res.risk_score <= 1.0

# ==========================================
# 3. TELEMETRY API TESTS (12 SECTORS)
# ==========================================
def test_telemetry_mock_mode():
    response = client.get("/api/telemetry/active-warnings?live=false")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 12
    assert data[0]["hazard_level"] == "CRITICAL"

def test_telemetry_evaluate_custom_zone():
    payload = {
        "zone_id": "ZONE-TEST",
        "precipitation_mm_hr": 65.0,
        "water_level_deviation_m": 1.2,
        "soil_saturation_index": 0.8,
        "population_density_sq_km": 22000,
    }
    response = client.post("/api/telemetry/evaluate-zone", json=payload)
    assert response.status_code == 200
    assert "risk_score" in response.json()

@patch("app.routers.telemetry.httpx.AsyncClient.get", side_effect=Exception("API Timeout"))
def test_telemetry_live_api_failure_resilience(mock_get):
    response = client.get("/api/telemetry/active-warnings?live=true")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 12

# ==========================================
# 4. TRIAGE AGENT FALLBACK TESTS (AGENT 2)
# ==========================================
@pytest.mark.asyncio
async def test_triage_fallback_flood():
    with patch("app.agents.triage.client", None):
        result = await assess_incident(
            title="Severe Waterlogging",
            description="Basement submerged, water entering ground floor",
        )
        assert result.severity_level in ["High", "Critical"]
        assert len(result.recommended_assets) > 0

@pytest.mark.asyncio
async def test_triage_fallback_fire():
    with patch("app.agents.triage.client", None):
        result = await assess_incident(
            title="Building Fire",
            description="Heavy smoke and blaze on third floor",
        )
        assert result.severity_level == "Critical"
        assert len(result.recommended_assets) > 0

# ==========================================
# 5. INCIDENT API TESTS
# ==========================================
def test_incident_report_and_list():
    payload = {
        "title": "Structural Crack",
        "description": "Wall collapse risk near station",
        "latitude": 19.1505,
        "longitude": 72.8377,
        "reported_by": "Citizen"
    }
    post_res = client.post("/api/incidents/report", json=payload)
    assert post_res.status_code == 200
    created = post_res.json()
    assert created["id"].startswith("INC-")

    get_res = client.get("/api/incidents/")
    assert get_res.status_code == 200
    assert any(i["id"] == created["id"] for i in get_res.json())

def test_incident_invalid_payload():
    response = client.post("/api/incidents/report", json={"title": "Incomplete"})
    assert response.status_code == 422

# ==========================================
# 6. RELIEF LOGISTICS API TESTS (AGENT 3)
# ==========================================
def test_relief_inventory_and_shelters():
    inv_res = client.get("/api/relief/inventory")
    assert inv_res.status_code == 200
    assert len(inv_res.json()) == 4

    sh_res = client.get("/api/relief/shelters")
    assert sh_res.status_code == 200
    assert len(sh_res.json()) == 3

def test_relief_dispatch_hazard_routing():
    # Structural collapse hazard should route Shoring & Urban SAR Brigade
    res_collapse = client.post(
        "/api/relief/optimize-dispatch/INC-TEST01?severity=Critical&hazard=structural_instability"
    )
    assert res_collapse.status_code == 200
    data = res_collapse.json()
    assert data["mission_id"].startswith("DISPATCH-")
    assert "Shoring" in data["assigned_unit"] or "SAR" in data["assigned_unit"]

    # Flood hazard should route NDRF Boat Unit
    res_flood = client.post(
        "/api/relief/optimize-dispatch/INC-TEST02?severity=Critical&hazard=flood_inundation"
    )
    assert res_flood.status_code == 200
    assert "NDRF" in res_flood.json()["assigned_unit"]

# ==========================================
# 7. HISTORICAL REPLAY API TESTS (2012-2026)
# ==========================================
def test_historical_dates_metadata():
    response = client.get("/api/historical/dates")
    assert response.status_code == 200
    data = response.json()
    assert data.get("start_date") == "2012-01-01"
    assert data.get("end_date") == "2026-12-31"
    assert data.get("zones_count") == 12

def test_historical_replay_2017_flood():
    response = client.get("/api/historical/replay?date=2017-09-20")
    assert response.status_code == 200
    data = response.json()
    assert data["date"] == "2017-09-20"
    assert data["zones_evaluated"] == 12
    assert len(data["results"]) == 12
    assert data["results"][0]["hazard_level"] == "CRITICAL"

def test_historical_extreme_events():
    response = client.get("/api/historical/extreme-events?min_rain_mm=120&limit=5")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] <= 5
    assert len(data["events"]) > 0
    