import { Link } from 'react-router';
import FavoriteButton from "./FavoriteButton.jsx";
import PlacePhoto from "./PlacePhoto.jsx";
import { PLACE_TYPES } from "../placeTypes.js";

export default function PlaceCard({ place }) {
  return (
    <div className="card h-100">
      <PlacePhoto place={place} />
      <FavoriteButton
        place={place}
        className="position-absolute top-0 end-0 m-2"
        style={{ zIndex: 2 }}
      />
      <div className="card-body">
        <span className="badge text-bg-secondary mb-2">
          {PLACE_TYPES[place.contenttypeid] || "기타"}
        </span>
        <h2 className="h6 card-title">
          <Link
            to={`/places/${place.contentid}`}
            className="stretched-link text-decoration-none"
          >
            {place.title}
          </Link>
        </h2>
        <p className="card-text text-muted small mb-0">{place.addr1}</p>
      </div>
    </div>
  );
}
