import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from 'react-router';
import { api } from "../api.js";
import AddToTrip from "../components/AddToTrip.jsx";
import FavoriteButton from "../components/FavoriteButton.jsx";
import PlacePhoto from "../components/PlacePhoto.jsx";
import { PLACE_TYPES } from "../placeTypes.js";

export default function PlaceDetail() {
  const { contentid } = useParams();
  const navigate = useNavigate();
  const [result, setResult] = useState({ key: null, place: null, error: "" });

  useEffect(() => {
    let cancelled = false;
    api(`/api/places/${encodeURIComponent(contentid)}`)
      .then((data) => {
        if (!cancelled) setResult({ key: contentid, place: data, error: "" });
      })
      .catch((e) => {
        if (!cancelled)
          setResult({ key: contentid, place: null, error: e.message });
      });
    return () => {
      cancelled = true;
    };
  }, [contentid]);

  const current = result.key === contentid;
  const place = current ? result.place : null;
  const error = current ? result.error : "";

  return (
    <div className="container py-4" style={{ maxWidth: 800 }}>
      <button
        className="btn btn-link px-0 mb-3"
        onClick={() => navigate(-1)}
      >
        <i className="bi bi-arrow-left me-1"></i>목록으로
      </button>

      {error && (
        <div className="alert alert-danger">
          {error} <Link to="/places">전체 목록 보기</Link>
        </div>
      )}
      {!error && place === null && <p className="text-muted">불러오는 중...</p>}
      {place && (
        <>
          <PlacePhoto place={place} height={320} />
          <span className="badge text-bg-secondary mt-3">
            {PLACE_TYPES[place.contenttypeid] || "기타"}
          </span>
          <div className="d-flex align-items-center gap-2 mt-2">
            <h1 className="h3 mb-0">{place.title}</h1>
            <FavoriteButton place={place} />
          </div>
          <p className="text-muted">
            <i className="bi bi-geo-alt me-1"></i>
            {place.addr1}
          </p>
          <AddToTrip key={place.contentid} contentid={place.contentid} />
          {place.overview && (
            <p style={{ whiteSpace: "pre-line" }}>{place.overview}</p>
          )}
          <p className="text-muted small">
            좌표: {place.mapy}, {place.mapx}
          </p>
        </>
      )}

    </div>
  );
}
