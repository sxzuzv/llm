import { useEffect, useState } from "react";
import { Link, useSearchParams } from 'react-router';
import { api } from "../api.js";
import PlaceCard from "../components/PlaceCard.jsx";
import { PLACE_TYPES } from "../placeTypes.js";

export default function PlaceList() {
  const [searchParams, setSearchParams] = useSearchParams();
  const type = searchParams.get("contenttypeid") || "";
  const q = searchParams.get("q") || "";
  const mode = searchParams.get("mode") === "sentence" ? "sentence" : "keyword";
  const key = mode + "|" + type + "|" + q;
  const [input, setInput] = useState(q);
  const [result, setResult] = useState({ key: null, places: null, error: "" });

  useEffect(() => {
    let cancelled = false;
    let path;
    if (mode === "sentence") {
      if (!q) return;
      path = "/api/places/similar?q=" + encodeURIComponent(q);
    } else {
      const params = new URLSearchParams();
      if (type) params.set("contenttypeid", type);
      if (q) params.set("q", q);
      const query = params.toString();
      path = "/api/places" + (query ? `?${query}` : "");
    }
    api(path)
      .then((data) => {
        if (!cancelled) setResult({ key, places: data, error: "" });
      })
      .catch((e) => {
        if (!cancelled) setResult({ key, places: null, error: e.message });
      });
    return () => {
      cancelled = true;
    };
  }, [mode, type, q, key]);

  const waiting = mode === "sentence" && !q;
  const current = waiting || result.key === key;
  const places = waiting ? [] : current ? result.places : null;
  const error = current ? result.error : "";

  function go(nextMode, nextType, nextQ) {
    const next = {};
    if (nextMode === "sentence") next.mode = "sentence";
    if (nextType && nextMode !== "sentence") next.contenttypeid = nextType;
    if (nextQ.trim()) next.q = nextQ.trim();
    setSearchParams(next);
  }

  function pick(id) {
    go(mode, id, q);
  }

  function switchMode(nextMode) {
    setInput("");
    go(nextMode, "", "");
  }

  function search(e) {
    e.preventDefault();
    go(mode, type, input);
  }

  return (
    <div className="container py-4">
      <h1 className="h3 mb-3">
        <Link to="/" className="text-decoration-none text-reset">
          <i className="bi bi-compass me-2"></i>경주 장소
        </Link>
      </h1>

      <div className="btn-group mb-2" role="group">
        <button
          className={"btn btn-sm " + (mode === "keyword" ? "btn-dark" : "btn-outline-dark")}
          onClick={() => switchMode("keyword")}
        >
          키워드 검색
        </button>
        <button
          className={"btn btn-sm " + (mode === "sentence" ? "btn-dark" : "btn-outline-dark")}
          onClick={() => switchMode("sentence")}
        >
          문장 검색
        </button>
      </div>

      <form className="d-flex gap-2 mb-3" role="search" onSubmit={search}>
        <input
          className="form-control"
          type="search"
          placeholder={
            mode === "sentence"
              ? "가고 싶은 곳을 문장으로 (예: 조용히 산책하기 좋은 곳)"
              : "장소 이름으로 찾기 (예: 첨성대, 카페)"
          }
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button className="btn btn-primary text-nowrap">
          <i className="bi bi-search me-1"></i>찾기
        </button>
      </form>

      {mode === "keyword" && (
      <ul className="nav nav-pills mb-3">
        <li className="nav-item">
          <button
            className={"nav-link" + (type === "" ? " active" : "")}
            onClick={() => pick("")}
          >
            전체
          </button>
        </li>
        {Object.entries(PLACE_TYPES).map(([id, name]) => (
          <li className="nav-item" key={id}>
            <button
              className={"nav-link" + (type === id ? " active" : "")}
              onClick={() => pick(id)}
            >
              {name}
            </button>
          </li>
        ))}
      </ul>
      )}

      {error && <div className="alert alert-danger">{error}</div>}
      {!error && places === null && <p className="text-muted">불러오는 중...</p>}
      {places && places.length === 0 && (
        <p className="text-muted">
          {mode === "sentence"
            ? "가고 싶은 곳을 문장으로 적어 보세요. 뜻이 가까운 장소 다섯 곳을 찾습니다."
            : q
              ? `"${q}"(이)가 들어간 장소가 없습니다.`
              : "이 분류에는 장소가 없습니다."}
        </p>
      )}
      {places && places.length > 0 && (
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
