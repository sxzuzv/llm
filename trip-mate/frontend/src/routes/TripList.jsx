import { useEffect, useState } from "react";
import { Link } from "react-router";
import { api } from "../api.js";
import { formatDate, formatDateTime } from "./dates.js";
import NavBar from "./NavBar.jsx";
import "./trips.css";

export default function TripList() {
  const [trips, setTrips] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let ignore = false;
    api("/api/trips")
      .then((result) => {
        if (!ignore) setTrips(result);
      })
      .catch((e) => {
        if (!ignore) setError(e.message);
      });
    return () => {
      ignore = true;
    };
  }, []);

  async function remove(trip) {
    // 삭제 Alert (문구는 스펙 그대로)
    if (!window.confirm("일정을 삭제하시겠습니까? 삭제 후 되돌릴 수 없습니다.")) return;
    setError("");
    try {
      await api(`/api/trips/${trip.id}`, { method: "DELETE" });
      setTrips((list) => list.filter((t) => t.id !== trip.id));
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <>
      <NavBar />
      <main className="container py-4">
        <div className="d-flex justify-content-between align-items-center mb-4">
          <h1 className="h4 mb-0">내 일정</h1>
          <Link to="/trips/new" className="btn btn-secondary">
            <i className="bi bi-plus-lg me-1"></i>새 일정
          </Link>
        </div>

        {error && (
          <div className="alert alert-secondary" role="alert">
            <i className="bi bi-exclamation-circle me-2"></i>
            {error}
          </div>
        )}

        {!trips && !error && (
          <div className="text-center py-5">
            <div className="spinner-border" role="status">
              <span className="visually-hidden">불러오는 중...</span>
            </div>
          </div>
        )}

        {trips && trips.length === 0 && (
          <p className="text-center text-muted py-5">
            아직 만든 일정이 없어요. 새 일정을 만들어 보세요.
          </p>
        )}

        {trips && trips.length > 0 && (
          <div className="row row-cols-1 row-cols-md-2 g-4">
            {trips.map((trip) => (
              <div className="col" key={trip.id}>
                <div className="card trip-card h-100 position-relative">
                  <div className="card-body">
                    {/* 수정 / 삭제: 카드 우측 상단. 링크 위에 떠서 따로 눌린다 */}
                    <div className="trip-actions">
                      <Link to={`/trips/${trip.id}/edit`} className="btn btn-sm btn-outline-secondary">
                        수정
                      </Link>
                      <button
                        type="button"
                        className="btn btn-sm btn-outline-secondary"
                        onClick={() => remove(trip)}
                      >
                        삭제
                      </button>
                    </div>
                    <h2 className="h5 card-title trip-title">
                      <Link
                        to={`/trips/${trip.id}`}
                        className="stretched-link text-body text-decoration-none"
                      >
                        {trip.name}
                      </Link>
                    </h2>
                    <p className="mb-1 small">
                      <i className="bi bi-calendar-event me-1"></i>
                      {formatDateTime(trip.start_at)} - {formatDateTime(trip.end_at)}
                    </p>
                    <p className="mb-0 small text-muted">
                      생성일 {formatDate(trip.created_at)} · 장소 {trip.place_count}곳
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </>
  );
}
