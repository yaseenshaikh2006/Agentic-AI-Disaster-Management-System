import React, { useEffect, useState } from "react";
import { Calendar, CloudRain, Wind, Thermometer, AlertTriangle, ArrowLeft, History, Map as MapIcon, LayoutGrid } from "lucide-react";
import { Link } from "react-router-dom";
import { MapContainer, TileLayer, Circle, Popup } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { replayHistoricalDate, getExtremeEvents } from "../services/api";

const LEVEL_STYLES = {
  CRITICAL: "bg-red-500/20 text-red-400 border-red-500/40",
  WARNING: "bg-amber-500/20 text-amber-400 border-amber-500/40",
  ADVISORY: "bg-sky-500/20 text-sky-400 border-sky-500/40",
  NORMAL: "bg-emerald-500/20 text-emerald-400 border-emerald-500/40",
};

const LEVEL_COLORS = {
  CRITICAL: "#ef4444",
  WARNING: "#f59e0b",
  ADVISORY: "#0ea5e9",
  NORMAL: "#10b981",
};

export default function HistoricalReplay() {
  const [selectedDate, setSelectedDate] = useState("2017-09-20");
  const [replayData, setReplayData] = useState(null);
  const [extremeEvents, setExtremeEvents] = useState([]);
  const [viewMode, setViewMode] = useState("cards");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadDate = async (dateToLoad) => {
    setLoading(true);
    setError("");
    try {
      const data = await replayHistoricalDate(dateToLoad);
      setReplayData(data);
    } catch (err) {
      setError(err.message || "Failed to load historical data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDate(selectedDate);
    getExtremeEvents("", 120, 8)
      .then((res) => setExtremeEvents(res.events || []))
      .catch(() => setExtremeEvents([]));
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    loadDate(selectedDate);
  };

  const handleQuickSelect = (date) => {
    setSelectedDate(date);
    loadDate(date);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 px-4 py-8 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-800 pb-5">
          <div>
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-1.5 text-sm text-sky-400 hover:text-sky-300 mb-2"
            >
              <ArrowLeft className="w-4 h-4" /> Back to Dashboard
            </Link>
            <h1 className="text-2xl sm:text-3xl font-bold flex items-center gap-2.5">
              <History className="w-7 h-7 text-sky-400" />
              15-Year Historical Disaster Replay
            </h1>
            <p className="text-slate-400 text-sm mt-1">
              Open-Meteo archive (2012-01-01 to 2026-12-31) evaluated live through Agent 1&apos;s hazard model.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="flex items-center gap-2">
            <div className="relative">
              <Calendar className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="date"
                min="2012-01-01"
                max="2026-12-31"
                value={selectedDate}
                onChange={(e) => setSelectedDate(e.target.value)}
                className="bg-slate-900 border border-slate-700 rounded-lg pl-9 pr-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-sky-500"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-white font-medium text-sm px-4 py-2 rounded-lg transition"
            >
              {loading ? "Loading..." : "Replay Date"}
            </button>
          </form>
        </div>

        {/* Notable Extreme Events Quick Picker */}
        {extremeEvents.length > 0 && (
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Jump to Peak Recorded Events (≥ 120 mm rainfall)
            </p>
            <div className="flex flex-wrap gap-2">
              {extremeEvents.map((ev) => (
                <button
                  key={ev.date}
                  onClick={() => handleQuickSelect(ev.date)}
                  className={`text-xs px-3 py-1.5 rounded-full border transition ${
                    selectedDate === ev.date
                      ? "bg-sky-600 border-sky-500 text-white"
                      : "bg-slate-900 border-slate-700 text-slate-300 hover:border-sky-500"
                  }`}
                >
                  {ev.date} · {ev.peak_rain_mm} mm ({ev.peak_zone.split(" ")[0]})
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="bg-red-500/10 border border-red-500/40 text-red-300 rounded-xl p-4 text-sm flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            {error}
          </div>
        )}

        {/* Results Header + View Toggle */}
        {replayData && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-slate-400">
              <span>
                Showing <strong className="text-slate-100">{replayData.zones_evaluated}</strong> sectors for{" "}
                <strong className="text-sky-400">{replayData.date}</strong>
              </span>

              <div className="inline-flex rounded-lg bg-slate-900 border border-slate-800 p-1">
                <button
                  onClick={() => setViewMode("cards")}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition ${
                    viewMode === "cards"
                      ? "bg-sky-600 text-white"
                      : "text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <LayoutGrid className="w-3.5 h-3.5" /> Cards
                </button>
                <button
                  onClick={() => setViewMode("map")}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition ${
                    viewMode === "map"
                      ? "bg-sky-600 text-white"
                      : "text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <MapIcon className="w-3.5 h-3.5" /> Map
                </button>
              </div>
            </div>

            {viewMode === "map" ? (
              <div className="h-[520px] rounded-xl overflow-hidden border border-slate-800 bg-slate-900">
                <MapContainer
                  center={[19.076, 72.8777]}
                  zoom={11}
                  scrollWheelZoom={true}
                  className="h-full w-full"
                >
                  <TileLayer
                    attribution='&copy; OpenStreetMap contributors'
                    url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                  />
                  {replayData.results
                    .filter((z) => z.lat != null && z.lon != null)
                    .map((zone) => {
                      const color = LEVEL_COLORS[zone.hazard_level] || LEVEL_COLORS.NORMAL;
                      return (
                        <Circle
                          key={zone.zone_id}
                          center={[zone.lat, zone.lon]}
                          radius={Math.max(zone.danger_radius_km || 1, 0.5) * 400}
                          pathOptions={{
                            color,
                            fillColor: color,
                            fillOpacity: 0.28,
                            weight: 2,
                          }}
                        >
                          <Popup>
                            <div className="text-slate-900 text-xs space-y-1 min-w-[180px]">
                              <div className="font-bold text-sm">{zone.name}</div>
                              <div>
                                Level: <strong>{zone.hazard_level}</strong> (Risk: {zone.risk_score})
                              </div>
                              <div>
                                Rain: {zone.metrics.precipitation_mm} mm · Wind: {zone.metrics.wind_speed_kmh} km/h
                              </div>
                              <div>Max Temp: {zone.metrics.temp_max_c}°C</div>
                              <div>Danger Radius: {zone.danger_radius_km} km</div>
                            </div>
                          </Popup>
                        </Circle>
                      );
                    })}
                </MapContainer>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {replayData.results.map((zone) => {
                  const badgeClass = LEVEL_STYLES[zone.hazard_level] || LEVEL_STYLES.NORMAL;
                  return (
                    <div
                      key={zone.zone_id}
                      className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 space-y-3 hover:border-slate-700 transition"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <h3 className="font-semibold text-slate-100 text-sm">{zone.name}</h3>
                          <p className="text-xs text-slate-500">{zone.zone_id}</p>
                        </div>
                        <span className={`text-xs font-semibold px-2.5 py-0.5 rounded-full border ${badgeClass}`}>
                          {zone.hazard_level}
                        </span>
                      </div>

                      <div className="grid grid-cols-3 gap-2 text-center bg-slate-950/60 rounded-lg p-2.5 border border-slate-800/80">
                        <div>
                          <CloudRain className="w-3.5 h-3.5 text-sky-400 mx-auto mb-1" />
                          <p className="text-xs font-semibold">{zone.metrics.precipitation_mm} mm</p>
                          <p className="text-[10px] text-slate-500">Rain</p>
                        </div>
                        <div>
                          <Wind className="w-3.5 h-3.5 text-teal-400 mx-auto mb-1" />
                          <p className="text-xs font-semibold">{zone.metrics.wind_speed_kmh} km/h</p>
                          <p className="text-[10px] text-slate-500">Wind</p>
                        </div>
                        <div>
                          <Thermometer className="w-3.5 h-3.5 text-amber-400 mx-auto mb-1" />
                          <p className="text-xs font-semibold">{zone.metrics.temp_max_c}°C</p>
                          <p className="text-[10px] text-slate-500">Max Temp</p>
                        </div>
                      </div>

                      <div className="flex items-center justify-between text-xs text-slate-300">
                        <span>
                          Risk Score: <strong>{zone.risk_score}</strong>
                        </span>
                        <span>
                          Danger Radius: <strong>{zone.danger_radius_km} km</strong>
                        </span>
                      </div>

                      {zone.extreme_tags?.length > 0 && (
                        <div className="flex flex-wrap gap-1.5">
                          {zone.extreme_tags.map((tag) => (
                            <span
                              key={tag}
                              className="text-[10px] bg-red-500/15 text-red-300 border border-red-500/30 px-2 py-0.5 rounded"
                            >
                              {tag}
                            </span>
                          ))}
                        </div>
                      )}

                      <p className="text-xs text-slate-400 leading-relaxed">{zone.alert_message}</p>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
