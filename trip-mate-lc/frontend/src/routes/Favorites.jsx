import { Link } from 'react-router';
import { useFavorites } from "../hooks/useFavorites.jsx";
import PlaceCard from "../components/PlaceCard.jsx";

export default function Favorites() {
  const { places } = useFavorites();

  return (
    <div className="container py-4">
      <h1 className="h3 mb-3">
        <i className="bi bi-heart-fill text-danger me-2"></i>찜한 장소
      </h1>
      {places.length === 0 ? (
        <p className="text-muted">
          아직 찜한 장소가 없습니다. <Link to="/places">장소 보러 가기</Link>
        </p>
      ) : (
        <>
          <p className="text-muted small">{places.length}곳</p>
          <div className="row row-cols-1 row-cols-sm-2 row-cols-lg-3 row-cols-xl-4 g-3">
            {places.map((p) => (
              <div className="col" key={p.contentid}>
                <PlaceCard place={p} />
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
