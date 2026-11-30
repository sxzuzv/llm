import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { api } from "../api.js";
import { formatDate, formatDateTime } from "./dates.js";
import NavBar from "./NavBar.jsx";
import TripCalendar, { PlaceChip, useBubble } from "./TripCalendar.jsx";
import "./trips.css";

// 일정 보기: 읽기 전용
export default function TripView() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [trip, setTrip] = useState(null);
  const [error, setError] = useState("");
  const [openKey, setOpenKey] = useBubble();

  useEffect(() => {
    let ignore = false;
    api(`/api/trips/${id}`)
      .then((result) => {
        if (!ignore) setTrip(result);
      })
      .catch((e) => {
        if (!ignore) setError(e.message);
      });
    return () => {
      ignore = true;
    };
  }, [id]);

  const undated = trip ? trip.places.filter((p) => !p.visit_date) : [];

  return (
    <>
      <NavBar />
      <main className="container py-4">
        <button
          type="button"
          className="btn btn-link text-body px-0 mb-3"
          onClick={() => navigate("/trips")}
        >
          <i className="bi bi-chevron-left me-1"></i>내 일정
        </button>

        {error && (
          <div className="alert alert-secondary" role="alert">
            <i className="bi bi-exclamation-circle me-2"></i>
            {error}
          </div>
        )}

        {trip && (
          <>
            <div className="d-flex justify-content-between align-items-start mb-3">
              <div>
                <h1 className="h4">{trip.name}</h1>
                <p className="mb-1">
                  <i className="bi bi-calendar-event me-1"></i>
                  {formatDateTime(trip.start_at)} - {formatDateTime(trip.end_at)}
                </p>
                <p className="small text-muted mb-0">생성일 {formatDate(trip.created_at)}</p>
              </div>
              <Link to={`/trips/${trip.id}/edit`} className="btn btn-sm btn-outline-secondary">
                수정
              </Link>
            </div>

            <TripCalendar
              startDate={trip.start_at.slice(0, 10)}
              endDate={trip.end_at.slice(0, 10)}
              places={trip.places}
            />

            <section className="mt-4">
              <h2 className="h6">날짜 미정</h2>
              {undated.length === 0 ? (
                <p className="small text-muted">날짜가 정해지지 않은 장소가 없어요.</p>
              ) : (
                <div className="undated-list">
                  {undated.map((p) => (
                    <PlaceChip
                      key={p.contentid}
                      place={p}
                      openKey={openKey}
                      setOpenKey={setOpenKey}
                      myKey={`undated:${p.contentid}`}
                    />
                  ))}
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </>
  );
}
