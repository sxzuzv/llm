import { useState } from "react";
import { Link } from 'react-router';
import { api } from "../api.js";
import { dayCount, formatPeriod } from "../tripDays.js";

export default function AddToTrip({ contentid }) {
  const [open, setOpen] = useState(false);
  const [trips, setTrips] = useState(null);
  const [tripId, setTripId] = useState("");
  const [day, setDay] = useState(1);
  const [error, setError] = useState("");
  const [done, setDone] = useState(null);

  async function toggle() {
    if (open) {
      setOpen(false);
      return;
    }
    setOpen(true);
    setError("");
    setDone(null);
    try {
      const data = await api("/api/trips");
      setTrips(data);
      setTripId(data.length > 0 ? String(data[0].id) : "");
      setDay(1);
    } catch (e) {
      setError(e.message);
    }
  }

  const trip = trips && trips.find((t) => String(t.id) === tripId);
  const days = trip ? dayCount(trip.start_date, trip.end_date) : 0;

  function pickTrip(e) {
    setTripId(e.target.value);
    setDay(1);
  }

  async function add(e) {
    e.preventDefault();
    setError("");
    setDone(null);
    try {
      await api(`/api/trips/${tripId}/places`, {
        method: "POST",
        body: JSON.stringify({ contentid, day: Number(day) }),
      });
      setDone({ id: trip.id, title: trip.title, day: Number(day) });
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="my-3">
      <button className="btn btn-outline-primary" onClick={toggle}>
        <i className="bi bi-calendar-plus me-1"></i>일정에 담기
      </button>

      {open && (
        <div className="card card-body mt-2">
          {trips === null && !error && (
            <span className="text-muted">불러오는 중...</span>
          )}
          {trips && trips.length === 0 && (
            <span>
              만든 일정이 없습니다. <Link to="/trips">일정 목록</Link>에서 먼저
              일정을 만들어 주세요.
            </span>
          )}
          {trips && trips.length > 0 && (
            <form className="row g-2" onSubmit={add}>
              <div className="col-12 col-md-7">
                <select
                  className="form-select"
                  value={tripId}
                  onChange={pickTrip}
                >
                  {trips.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.title} · {formatPeriod(t.start_date, t.end_date)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="col-6 col-md-3">
                <select
                  className="form-select"
                  value={day}
                  onChange={(e) => setDay(e.target.value)}
                >
                  {Array.from({ length: days }, (_, i) => i + 1).map((n) => (
                    <option key={n} value={n}>
                      {n}일차
                    </option>
                  ))}
                </select>
              </div>
              <div className="col-6 col-md-2 d-grid">
                <button className="btn btn-primary">담기</button>
              </div>
            </form>
          )}
          {error && <div className="alert alert-danger mt-2 mb-0">{error}</div>}
          {done && (
            <div className="alert alert-success mt-2 mb-0">
              "{done.title}" {done.day}일차에 담았습니다.{" "}
              <Link to={`/trips/${done.id}`}>일정 보기</Link>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
