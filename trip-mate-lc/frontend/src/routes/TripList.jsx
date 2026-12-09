import { useEffect, useState } from "react";
import { Link } from 'react-router';
import { api } from "../api.js";
import { formatPeriod } from "../tripDays.js";

const EMPTY_FORM = { title: "", start_date: "", end_date: "" };

export default function TripList() {
  const [trips, setTrips] = useState(null);
  const [error, setError] = useState("");
  const [reload, setReload] = useState(0);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");

  useEffect(() => {
    let cancelled = false;
    api("/api/trips")
      .then((data) => {
        if (!cancelled) {
          setTrips(data);
          setError("");
        }
      })
      .catch((e) => {
        if (!cancelled) setError(e.message);
      });
    return () => {
      cancelled = true;
    };
  }, [reload]);

  function change(e) {
    setForm({ ...form, [e.target.name]: e.target.value });
  }

  async function create(e) {
    e.preventDefault();
    setFormError("");
    try {
      await api("/api/trips", { method: "POST", body: JSON.stringify(form) });
      setForm(EMPTY_FORM);
      setReload(reload + 1);
    } catch (err) {
      setFormError(err.message);
    }
  }

  return (
    <div className="container py-4" style={{ maxWidth: 800 }}>
      <h1 className="h3 mb-3">
        <Link to="/" className="text-decoration-none text-reset">
          <i className="bi bi-calendar-event me-2"></i>내 일정
        </Link>
      </h1>

      <form className="card card-body mb-4" onSubmit={create}>
        <h2 className="h6">새 일정 만들기</h2>
        <div className="row g-2">
          <div className="col-12 col-md-4">
            <input
              className="form-control"
              name="title"
              placeholder="제목"
              value={form.title}
              onChange={change}
              maxLength={100}
              required
            />
          </div>
          <div className="col-6 col-md-3">
            <input
              className="form-control"
              type="date"
              name="start_date"
              value={form.start_date}
              onChange={change}
              required
            />
          </div>
          <div className="col-6 col-md-3">
            <input
              className="form-control"
              type="date"
              name="end_date"
              value={form.end_date}
              min={form.start_date}
              onChange={change}
              required
            />
          </div>
          <div className="col-12 col-md-2 d-grid">
            <button className="btn btn-primary text-nowrap">만들기</button>
          </div>
        </div>
        {formError && <div className="alert alert-danger mt-3 mb-0">{formError}</div>}
      </form>

      {error && <div className="alert alert-danger">{error}</div>}
      {!error && trips === null && <p className="text-muted">불러오는 중...</p>}
      {trips && trips.length === 0 && (
        <p className="text-muted">
          아직 만든 일정이 없습니다. 위에서 새 일정을 만들어 보세요.
        </p>
      )}
      {trips && trips.length > 0 && (
        <div className="row row-cols-1 row-cols-sm-2 g-3">
          {trips.map((t) => (
            <div className="col" key={t.id}>
              <div className="card h-100">
                <div className="card-body">
                  <h2 className="h6 card-title">
                    <Link
                      to={`/trips/${t.id}`}
                      className="stretched-link text-decoration-none"
                    >
                      {t.title}
                    </Link>
                  </h2>
                  <p className="card-text text-muted small mb-1">
                    {formatPeriod(t.start_date, t.end_date)}
                  </p>
                  <p className="card-text small mb-0">
                    <i className="bi bi-geo-alt me-1"></i>장소 {t.place_count}곳
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
