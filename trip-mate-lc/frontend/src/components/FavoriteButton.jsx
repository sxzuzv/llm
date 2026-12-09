import { useFavorites } from "../hooks/useFavorites.jsx";

export default function FavoriteButton({ place, className = "", style }) {
  const { isFavorite, isPending, toggle } = useFavorites();
  const liked = isFavorite(place.contentid);

  return (
    <button
      type="button"
      className={"btn btn-light rounded-circle border " + className}
      style={style}
      aria-label={liked ? "찜 취소" : "찜하기"}
      title={liked ? "찜 취소" : "찜하기"}
      aria-pressed={liked}
      disabled={isPending(place.contentid)}
      onClick={() => toggle(place)}
    >
      <i className={liked ? "bi bi-heart-fill text-danger" : "bi bi-heart"}></i>
    </button>
  );
}
