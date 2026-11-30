import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { api } from "../api.js";
import NavBar from "./NavBar.jsx";
import PlaceCard from "./PlaceCard.jsx";
import Pagination from "./Pagination.jsx";
import SearchBar from "./SearchBar.jsx";
import "./home.css";

const SIZE = 12; // 3열이면 4줄로 딱 맞는다

// 검색어(q) · 쪽(page)은 주소창에 남긴다.
export default function Home() {
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const page = Math.max(1, parseInt(params.get("page"), 10) || 1);

  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [likeError, setLikeError] = useState("");
  const [pending, setPending] = useState(() => new Set()); // 요청 중인 장소(contentid)

  useEffect(() => {
    let ignore = false; // 오래된 요청의 응답이 늦게 와도 화면을 덮어쓰지 않는다
    setLoading(true);
    setError("");

    const query = new URLSearchParams({ page, size: SIZE });
    if (q) query.set("q", q);

    api(`/api/places?${query}`)
      .then((result) => {
        if (!ignore) setData(result);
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
  }, [q, page]);

  // 검색은 주소를 덮어쓴다(replace) — 글자마다 "뒤로 가기" 기록이 쌓이지 않게
  const search = useCallback(
    (keyword) => setParams(keyword ? { q: keyword } : {}, { replace: true }),
    [setParams],
  );

  // 한 장소의 좋아요 상태만 바꾼다
  function patchPlace(contentid, changes) {
    setData((current) =>
      current && {
        ...current,
        items: current.items.map((item) =>
          item.contentid === contentid ? { ...item, ...changes } : item,
        ),
      },
    );
  }

  // 하트를 누르면 서버 응답을 기다리지 않고 화면부터 바꾼다.
  // 서버가 실패하면 원래대로 돌리고, 성공하면 서버가 준 값으로 맞춘다.
  async function toggleLike(place) {
    const id = place.contentid;
    if (pending.has(id)) return; // 같은 장소를 연달아 누르는 것을 막는다
    setPending((set) => new Set(set).add(id));
    setLikeError("");

    const before = { liked: place.liked, like_count: place.like_count };
    patchPlace(id, {
      liked: !before.liked,
      like_count: before.like_count + (before.liked ? -1 : 1),
    });

    try {
      const result = await api(`/api/places/${id}/like`, { method: "POST" });
      patchPlace(id, { liked: result.liked, like_count: result.like_count });
    } catch (e) {
      patchPlace(id, before);
      setLikeError(e.message);
    } finally {
      setPending((set) => {
        const next = new Set(set);
        next.delete(id);
        return next;
      });
    }
  }

  function goPage(nextPage) {
    const next = new URLSearchParams(params);
    if (nextPage > 1) next.set("page", String(nextPage));
    else next.delete("page");
    setParams(next);
    window.scrollTo({ top: 0 });
  }

  return (
    <>
      <NavBar />
      <main className="container py-4">
        <SearchBar value={q} onSearch={search} />

        {loading && !data && (
          <div className="text-center py-5">
            <div className="spinner-border text-secondary" role="status">
              <span className="visually-hidden">불러오는 중...</span>
            </div>
          </div>
        )}

        {!loading && error && (
          <div className="alert alert-secondary" role="alert">
            <i className="bi bi-exclamation-circle me-2"></i>
            {error}
          </div>
        )}

        {!loading && !error && data && data.items.length === 0 && (
          <p className="text-center text-muted py-5">
            검색된 결과가 없어요. 다른 키워드로 검색해주세요.
          </p>
        )}

        {likeError && (
          <div className="alert alert-secondary" role="alert">
            <i className="bi bi-exclamation-circle me-2"></i>
            {likeError}
          </div>
        )}

        {/* 새 결과가 오는 동안에는 이전 카드를 흐리게 둔다 (깜빡임 방지) */}
        {!error && data && data.items.length > 0 && (
          <div className={loading ? "results-loading" : ""}>
            <p className="text-muted small">총 {data.total}곳</p>
            <div className="row row-cols-1 row-cols-md-2 row-cols-lg-3 g-4">
              {data.items.map((place) => (
                <div className="col" key={place.contentid}>
                  <PlaceCard place={place} onToggleLike={toggleLike} />
                </div>
              ))}
            </div>
            <Pagination
              page={data.page}
              totalPages={Math.ceil(data.total / data.size)}
              onPage={goPage}
            />
          </div>
        )}
      </main>
    </>
  );
}
