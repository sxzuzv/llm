import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../api.js";

const FavoritesContext = createContext(null);

export function FavoritesProvider({ children }) {
  const [places, setPlaces] = useState([]);
  const [pending, setPending] = useState(() => new Set());
  const [error, setError] = useState("");

  const reload = useCallback(() => {
    return api("/api/favorites")
      .then((data) => setPlaces(data))
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  async function toggle(place) {
    if (pending.has(place.contentid)) return;
    const liked = places.some((p) => p.contentid === place.contentid);
    setError("");
    setPending((s) => new Set(s).add(place.contentid));
    setPlaces((list) =>
      liked
        ? list.filter((p) => p.contentid !== place.contentid)
        : [place, ...list],
    );
    try {
      await api(`/api/favorites/${encodeURIComponent(place.contentid)}`, {
        method: liked ? "DELETE" : "PUT",
      });
    } catch (e) {
      setError(e.message);
      await reload();
    } finally {
      setPending((s) => {
        const next = new Set(s);
        next.delete(place.contentid);
        return next;
      });
    }
  }

  const value = {
    places,
    count: places.length,
    error,
    isFavorite: (contentid) => places.some((p) => p.contentid === contentid),
    isPending: (contentid) => pending.has(contentid),
    toggle,
  };
  return (
    <FavoritesContext.Provider value={value}>{children}</FavoritesContext.Provider>
  );
}

export function useFavorites() {
  return useContext(FavoritesContext);
}
