import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router";
import { api } from "../api.js";
import NavBar from "./NavBar.jsx";
import "./home.css";

export default function PlaceDetail() {
  const { contentid } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  // 카드에서 들어왔으면 그 목록(검색어 · 쪽)으로, 주소로 바로 들어왔으면 처음 화면으로
  const backTo = location.state?.from ?? "/";

  const [place, setPlace] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [likeError, setLikeError] = useState("");
  const [liking, setLiking] = useState(false);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError("");
    setPlace(null);

    api(`/api/places/${contentid}`)
      .then((result) => {
        if (!ignore) setPlace(result);
      })
      .catch((e) => {
        if (!ignore) setError(e.message);
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [contentid]);

  // 하트를 누르면 서버 응답을 기다리지 않고 화면부터 바꾼다 (목록과 같은 방식)
  async function toggleLike() {
    if (liking) return;
    setLiking(true);
    setLikeError("");

    const before = { liked: place.liked, like_count: place.like_count };
    setPlace({
      ...place,
      liked: !before.liked,
      like_count: before.like_count + (before.liked ? -1 : 1),
    });

    try {
      const result = await api(`/api/places/${contentid}/like`, { method: "POST" });
      setPlace((current) => ({ ...current, liked: result.liked, like_count: result.like_count }));
    } catch (e) {
      setPlace((current) => ({ ...current, ...before }));
      setLikeError(e.message);
    } finally {
      setLiking(false);
    }
  }

  const backButton = (
    <button
      type="button"
      className="btn btn-link text-body px-0 mb-3"
      onClick={() => navigate(backTo)}
    >
      <i className="bi bi-chevron-left me-1"></i>목록으로
    </button>
  );

  return (
    <>
      <NavBar />
      <main className="container py-4 detail-main">
        {backButton}

        {loading && (
          <div className="text-center py-5">
            <div className="spinner-border" role="status">
              <span className="visually-hidden">불러오는 중...</span>
            </div>
          </div>
        )}

        {!loading && error && (
          <div className="alert alert-secondary" role="alert">
            <i className="bi bi-exclamation-circle me-2"></i>
            {error}
            <div className="mt-2">
              <Link to="/" className="alert-link">
                처음 화면으로
              </Link>
            </div>
          </div>
        )}

        {place && (
          <article className="card detail-card">
            {place.firstimage ? (
              <div className="position-relative">
                <img src={place.firstimage} alt={place.title} className="card-img-top detail-img" />
                <span className="photo-credit">사진: 한국관광공사</span>
              </div>
            ) : (
              <div className="detail-img place-img-empty"></div>
            )}

            <div className="card-body">
              <h1 className="h3 card-title">{place.title}</h1>
              <p className="text-muted mb-3">{place.addr1}</p>

              <div className="d-flex align-items-center gap-4 text-muted mb-3">
                <span>
                  <i className="bi bi-star me-1"></i>평점 <span className="card-value"></span>
                </span>
                <span className="d-flex align-items-center">
                  <button
                    type="button"
                    className="like-btn"
                    aria-pressed={place.liked}
                    aria-label={place.liked ? "좋아요 해제" : "좋아요"}
                    onClick={toggleLike}
                  >
                    {place.liked ? "♥️" : "🤍"}
                  </button>
                  <span className="ms-1">좋아요</span>
                  {/* <span className="ms-1">좋아요 {place.like_count}개</span> */}
                </span>
              </div>

              {likeError && (
                <div className="alert alert-secondary" role="alert">
                  <i className="bi bi-exclamation-circle me-2"></i>
                  {likeError}
                </div>
              )}

              {place.overview && <p className="detail-overview">{place.overview}</p>}

              {/* 모양만 있고 눌러도 동작하지 않는다 (일정 기능은 추후 추가) */}
              <div className="text-center mt-4">
                <button type="button" className="btn schedule-btn">
                  <i className="bi bi-calendar-plus me-2"></i>내 일정에 추가
                </button>
              </div>
            </div>
          </article>
        )}
      </main>
    </>
  );
}
