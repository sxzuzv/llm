import { Link, useLocation } from "react-router";

// 평점은 데이터가 없다. 칸만 두고 값은 비워 둔다.
// 카드를 누르면 상세 화면으로 간다. 하트만 누르면 이동하지 않고 좋아요만 바뀐다.
export default function PlaceCard({ place, onToggleLike }) {
  const location = useLocation();
  // 상세의 '목록으로' 버튼이 검색어 · 쪽이 남은 이 주소로 돌아오게 알려 준다
  const from = location.pathname + location.search;

  return (
    <div className="card place-card h-100 position-relative">
      {place.firstimage ? (
        <div className="position-relative">
          <img
            src={place.firstimage}
            alt={place.title}
            className="card-img-top place-img"
            loading="lazy"
          />
          <span className="photo-credit">사진: 한국관광공사</span>
        </div>
      ) : (
        <div className="place-img place-img-empty"></div>
      )}
      <div className="card-body">
        <h5 className="card-title place-title">
          {/* stretched-link: 이 링크가 카드 전체를 누를 수 있게 넓힌다 */}
          <Link
            to={`/places/${place.contentid}`}
            state={{ from }}
            className="stretched-link text-body text-decoration-none"
          >
            {place.title}
          </Link>
        </h5>
        <p className="card-text text-muted small mb-2">{place.addr1}</p>
        {/* 이 장소가 담긴 내 일정의 이름(타이틀만). 없으면 아무것도 그리지 않는다 */}
        {place.trip_names.length > 0 && (
          <ul className="trip-badges list-unstyled" aria-label="담긴 일정">
            {place.trip_names.map((name, i) => (
              <li key={i} className="trip-badge" title={name}>
                <i className="bi bi-calendar-check me-1"></i>
                {name}
              </li>
            ))}
          </ul>
        )}
        <div className="d-flex align-items-center gap-3 small text-muted">
          <span>
            <i className="bi bi-star me-1"></i>평점 <span className="card-value"></span>
          </span>
          <span className="d-flex align-items-center">
            <button
              type="button"
              className="like-btn"
              aria-pressed={place.liked}
              aria-label={place.liked ? "좋아요 해제" : "좋아요"}
              onClick={() => onToggleLike(place)}
            >
              {place.liked ? "♥️" : "🤍"}
            </button>
            <span className="ms-1">좋아요</span>
            {/* <span className="ms-1">찜 {place.like_count ? place.like_count : 0}개</span> */}
          </span>
        </div>
      </div>
    </div>
  );
}