import time
import httpx
import json
from pathlib import Path
from datetime import datetime

# 12 Mumbai/Thane sectors matching Agent 1
ZONES = [
    {"zone_id": "ZONE-KURLA-MITHI", "name": "Kurla / BKC (Mithi River Basin)", "lat": 19.0657, "lon": 72.8687, "base_sat": 0.65, "pop_density": 28000},
    {"zone_id": "ZONE-ANDHERI-SUBWAY", "name": "Andheri Subway Corridor", "lat": 19.1197, "lon": 72.8464, "base_sat": 0.50, "pop_density": 25000},
    {"zone_id": "ZONE-HINDMATA-DADAR", "name": "Dadar / Hindmata Low-Point", "lat": 19.0178, "lon": 72.8478, "base_sat": 0.55, "pop_density": 22000},
    {"zone_id": "ZONE-THANE-CREEK", "name": "Thane Creek - Kalwa Basin", "lat": 19.1943, "lon": 72.9781, "base_sat": 0.48, "pop_density": 19000},
    {"zone_id": "ZONE-SION-CIRCLE", "name": "Sion Circle - GTB Nagar Junction", "lat": 19.0390, "lon": 72.8619, "base_sat": 0.52, "pop_density": 24000},
    {"zone_id": "ZONE-GHATKOPAR", "name": "Ghatkopar East-West Corridor", "lat": 19.0860, "lon": 72.9090, "base_sat": 0.45, "pop_density": 23000},
    {"zone_id": "ZONE-BANDRA-COAST", "name": "Bandra Coastal Belt", "lat": 19.0596, "lon": 72.8295, "base_sat": 0.42, "pop_density": 21000},
    {"zone_id": "ZONE-CHEMBUR", "name": "Chembur - Trombay Basin", "lat": 19.0522, "lon": 72.9005, "base_sat": 0.46, "pop_density": 20000},
    {"zone_id": "ZONE-MAHIM-CREEK", "name": "Mahim Creek & Causeway", "lat": 19.0354, "lon": 72.8422, "base_sat": 0.50, "pop_density": 22000},
    {"zone_id": "ZONE-MALAD-SUBWAY", "name": "Malad Subway Corridor", "lat": 19.1874, "lon": 72.8484, "base_sat": 0.51, "pop_density": 24000},
    {"zone_id": "ZONE-BORIVALI-NP", "name": "Borivali National Park Fringe", "lat": 19.2307, "lon": 72.8567, "base_sat": 0.38, "pop_density": 17000},
    {"zone_id": "ZONE-COLABA-COAST", "name": "Colaba Coastal Line", "lat": 18.9067, "lon": 72.8147, "base_sat": 0.40, "pop_density": 18000},
]

START_DATE = "2012-01-01"
END_DATE = "2026-12-31"
OUTPUT_FILE = Path(__file__).resolve().parent.parent / "app" / "data" / "mumbai_weather_2012_2026.json"

def fetch_zone_history(client: httpx.Client, zone: dict) -> list[dict]:
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": zone["lat"],
        "longitude": zone["lon"],
        "start_date": START_DATE,
        "end_date": END_DATE,
        "daily": "precipitation_sum,rain_sum,wind_speed_10m_max,temperature_2m_max",
        "timezone": "Asia/Kolkata",
    }

    for attempt in range(1, 5):
        res = client.get(url, params=params, timeout=30.0)
        if res.status_code == 429:
            wait_sec = 10 * attempt
            print(f"  [429 Rate Limit] Waiting {wait_sec}s before retry {attempt}/4...")
            time.sleep(wait_sec)
            continue
        res.raise_for_status()
        daily = res.json().get("daily", {})

        dates = daily.get("time", [])
        precip = daily.get("precipitation_sum", [])
        wind = daily.get("wind_speed_10m_max", [])
        temp_max = daily.get("temperature_2m_max", [])

        records = []
        for i, d in enumerate(dates):
            records.append({
                "date": d,
                "precipitation_mm": precip[i] if i < len(precip) and precip[i] is not None else 0.0,
                "wind_speed_kmh": wind[i] if i < len(wind) and wind[i] is not None else 0.0,
                "temp_max_c": temp_max[i] if i < len(temp_max) and temp_max[i] is not None else 0.0,
            })
        return records

    raise RuntimeError(f"Failed to fetch {zone['zone_id']} after 4 retries due to rate limiting.")

def main():
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    dataset = {
        "metadata": {
            "source": "Open-Meteo Historical Weather Archive",
            "start_date": START_DATE,
            "end_date": END_DATE,
            "generated_at": datetime.now().isoformat(),
            "zones_count": len(ZONES),
        },
        "zones": {}
    }

    with httpx.Client() as client:
        for idx, zone in enumerate(ZONES):
            print(f"[{idx+1}/{len(ZONES)}] Fetching {zone['zone_id']} ({START_DATE} to {END_DATE})...")
            records = fetch_zone_history(client, zone)
            dataset["zones"][zone["zone_id"]] = {
                "meta": zone,
                "daily": records
            }
            print(f"  -> Saved {len(records)} daily records.")
            if idx < len(ZONES) - 1:
                time.sleep(3)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(dataset, f)

    print(f"\nDone! Saved full 15-year dataset to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
    