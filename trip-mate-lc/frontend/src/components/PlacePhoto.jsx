import { useState } from "react";

export default function PlacePhoto({ place, height = 180 }) {
  const [failed, setFailed] = useState(false);
  const hasPhoto = place.firstimage && !failed;

  return (
    <div>
      <div
        className="bg-light d-flex align-items-center justify-content-center overflow-hidden"
        style={{ height }}
      >
        {hasPhoto ? (
          <img
            src={place.firstimage}
            alt={place.title}
            loading="lazy"
            onError={() => setFailed(true)}
            style={{ width: "100%", height: "100%", objectFit: "contain" }}
          />
        ) : (
          <i className="bi bi-image text-muted fs-1"></i>
        )}
      </div>
      {hasPhoto && (
        <div className="text-muted small text-end px-1">사진: 한국관광공사</div>
      )}
    </div>
  );
}
