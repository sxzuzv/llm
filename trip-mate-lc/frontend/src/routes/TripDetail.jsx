import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from 'react-router';
import { api } from "../api.js";
import PlacePhoto from "../components/PlacePhoto.jsx";
import TripChat from "../components/TripChat.jsx";
import TripUploads from "../components/TripUploads.jsx";
import { formatPeriod } from "../tripDays.js";

export default function TripDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [result, setResult] = useState({ key: null, trip: null, error: "" });
  const [reload, setReload] = useState(0);
  const [form, setForm] = useState({ title: "", start_date: "", end_date: "" });
  const [formError, setFormError] = useState("");
  const [actionError, setActionError] = useState("");

  useEffect(() => {
    let cancelled = false;
    api(`/api/trips/${encodeURIComponent(id)}`)
      .then((data) => {
        if (cancelled) return;
        setResult({ key: id, trip: data, error: "" });
        setForm({
          title: data.title,
          start_date: data.start_date,
          end_date: data.end_date,
        });
      })
      .catch((e) => {
        if (!cancelled) setResult({ key: id, trip: null, error: e.message });
      });
    return () => {
      cancelled = true;
    };
  }, [id, reload]);

  const current = result.key === id;
  const trip = current ? result.trip : null;
  const error = current ? result.error : "";

  function change(e) {
    setForm({ ...form, [e.target.name]: e.target.value });
  }

  async function save(e) {
    e.preventDefault();
    setFormError("");
    try {
      await api(`/api/trips/${id}`, { method: "PUT", body: JSON.stringify(form) });
      setReload(reload + 1);
    } catch (err) {
      setFormError(err.message);
    }
  }

  async function remove() {
    if (!window.confirm("이 일정을 지울까요? 담긴 장소 연결도 함께 지워집니다.")) {
      return;
    }
    setActionError("");
    try {
      await api(`/api/trips/${id}`, { method: "DELETE" });
      navigate("/trips");
    } catch (err) {
      setActionError(err.message);
    }
  }

  async function removePlace(contentid) {
    setActionError("");
    try {
      await api(`/api/trips/${id}/places/${encodeURIComponent(contentid)}`, {
        method: "DELETE",
      });
      setReload(reload + 1);
    } catch (err) {
      setActionError(err.message);
    }
  }

  const days = [];
  if (trip) {
    for (const p of trip.places) {
      const last = days[days.length - 1];
      if (last && last.day === p.day) last.places.push(p);
      else days.push({ day: p.day, places: [p] });
    }
  }

  return (
    <div className="container py-4" style={{ maxWidth: 1200 }}>
      <Link to="/trips" className="btn btn-link px-0 mb-3">
        <i className="bi bi-arrow-left me-1"></i>일정 목록
      </Link>

      {error && (
        <div className="alert alert-danger">
          {error} <Link to="/trips">일정 목록 보기</Link>
        </div>
      )}
      {!error && trip === null && <p className="text-muted">불러오는 중...</p>}
      {trip && (
        <div className="row g-4">
          <div className="col-lg-7">
          <h1 className="h3">{trip.title}</h1>
          <p className="text-muted">
            {formatPeriod(trip.start_date, trip.end_date)}
          </p>

          <form className="card card-body mb-3" onSubmit={save}>
            <h2 className="h6">일정 고치기</h2>
            <div className="row g-2">
              <div className="col-12 col-md-5">
                <input
                  className="form-control"
                  name="title"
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
              <div className="col-12 col-md-1 d-grid">
                <button className="btn btn-primary">저장</button>
              </div>
            </div>
            {formError && (
              <div className="alert alert-danger mt-3 mb-0">{formError}</div>
            )}
          </form>

          <button className="btn btn-outline-danger mb-4" onClick={remove}>
            <i className="bi bi-trash me-1"></i>일정 지우기
          </button>

          {actionError && <div className="alert alert-danger">{actionError}</div>}

          {days.length === 0 && (
            <p className="text-muted">
              담긴 장소가 없습니다. <Link to="/places">장소 보러 가기</Link>에서
              "일정에 담기"를 눌러 보세요.
            </p>
          )}
          {days.map((d) => (
            <section className="mb-4" key={d.day}>
              <h2 className="h5">{d.day}일차</h2>
              <ul className="list-group">
                {d.places.map((p) => (
                  <li
                    className="list-group-item d-flex align-items-center gap-3"
                    key={p.contentid}
                  >
                    <div style={{ width: 120, flexShrink: 0 }}>
                      <PlacePhoto place={p} height={80} />
                    </div>
                    <div className="flex-grow-1">
                      <Link to={`/places/${p.contentid}`}>{p.title}</Link>
                      <div className="text-muted small">{p.addr1}</div>
                    </div>
                    <button
                      className="btn btn-sm btn-outline-secondary"
                      onClick={() => removePlace(p.contentid)}
                    >
                      빼기
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ))}
          </div>
          <div className="col-lg-5">
            <TripChat key={`chat-${id}`} tripId={id} onDone={() => setReload((r) => r + 1)} />
            <TripUploads key={`uploads-${id}`} tripId={id} />
          </div>
        </div>
      )}
    </div>
  );
}
