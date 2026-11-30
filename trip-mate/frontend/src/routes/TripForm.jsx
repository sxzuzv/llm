import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { api } from "../api.js";
import DateTimeField from "./DateTimeField.jsx";
import { dateRange, formatDate } from "./dates.js";
import NavBar from "./NavBar.jsx";
import TripCalendar from "./TripCalendar.jsx";
import "./trips.css";

const MAX_DAYS = 366;

// 분은 10분 단위(00~50)만 고른다. 예전에 다른 분으로 저장된 값은 가까운 앞 단위로 맞춰 보여 준다.
function toTenMinutes(value) {
  const minute = Math.floor(Number(value.slice(14, 16)) / 10) * 10;
  return `${value.slice(0, 14)}${String(minute).padStart(2, "0")}`;
}

// 일정 만들기(/trips/new) · 수정(/trips/:id/edit) 한 화면.
// 수정할 때는 담긴 장소의 날짜 고르기 · 장소 삭제도 여기서 한다. 저장 버튼을 눌러야 한꺼번에 저장된다.
export default function TripForm() {
  const { id } = useParams();
  const editing = Boolean(id);
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [start, setStart] = useState(""); // "YYYY-MM-DDTHH:mm"
  const [end, setEnd] = useState("");
  const [places, setPlaces] = useState([]);
  const [loading, setLoading] = useState(editing);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [tried, setTried] = useState(false); // 저장을 한 번 눌러 봤는가 (그 뒤부터 빈 이름을 알린다)

  useEffect(() => {
    if (!editing) return;
    let ignore = false;
    api(`/api/trips/${id}`)
      .then((trip) => {
        if (ignore) return;
        setName(trip.name);
        setStart(toTenMinutes(trip.start_at.slice(0, 16)));
        setEnd(toTenMinutes(trip.end_at.slice(0, 16)));
        setPlaces(trip.places);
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
  }, [id, editing]);

  const startDate = start.slice(0, 10);
  const endDate = end.slice(0, 10);
  const days = dateRange(startDate, endDate, MAX_DAYS + 1);

  let periodProblem = "";
  if (startDate.length === 10 && endDate.length === 10) {
    if (end < start) periodProblem = "종료 일시는 시작 일시보다 빠를 수 없어요.";
    else if (days.length > MAX_DAYS) periodProblem = "일정 기간은 최대 1년까지 정할 수 있어요.";
  }
  const nameProblem = tried && !name.trim() ? "일정 이름을 입력해 주세요." : "";
  const noPeriod = tried && (startDate.length !== 10 || endDate.length !== 10);

  // 날짜가 정해졌는데 (고친) 기간 밖인 장소: 먼저 정리해야 저장할 수 있다
  const periodOk = startDate.length === 10 && endDate.length === 10 && !periodProblem;
  const outside = periodOk
    ? places.filter((p) => p.visit_date && (p.visit_date < startDate || p.visit_date > endDate))
    : [];

  function setVisitDate(contentid, value) {
    setPlaces((list) =>
      list.map((p) => (p.contentid === contentid ? { ...p, visit_date: value || null } : p)),
    );
  }

  function removePlace(contentid) {
    setPlaces((list) => list.filter((p) => p.contentid !== contentid));
  }

  async function save(e) {
    e.preventDefault();
    setTried(true);
    setError("");
    if (!name.trim() || !periodOk || outside.length > 0) return;

    const body = {
      name: name.trim(),
      start_at: `${start}:00`,
      end_at: `${end}:00`,
    };
    setSaving(true);
    try {
      if (editing) {
        await api(`/api/trips/${id}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ...body,
            places: places.map((p) => ({ contentid: p.contentid, visit_date: p.visit_date })),
          }),
        });
        navigate(`/trips/${id}`);
      } else {
        await api("/api/trips", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        navigate("/trips");
      }
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <>
      <NavBar />
      <main className="container py-4 form-main">
        <h1 className="h4 mb-4">{editing ? "일정 수정" : "새 일정"}</h1>

        {loading && (
          <div className="text-center py-5">
            <div className="spinner-border" role="status">
              <span className="visually-hidden">불러오는 중...</span>
            </div>
          </div>
        )}

        {!loading && editing && error && !name && (
          <div className="alert alert-secondary" role="alert">
            <i className="bi bi-exclamation-circle me-2"></i>
            {error}
          </div>
        )}

        {!loading && (!editing || name) && (
          <form onSubmit={save} noValidate>
            <div className="mb-3">
              <label className="form-label" htmlFor="trip-name">
                일정명
              </label>
              <input
                id="trip-name"
                className={`form-control ${nameProblem ? "is-invalid" : ""}`}
                maxLength={100}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="예: 경주 1박 2일"
              />
              {nameProblem && <div className="invalid-feedback">{nameProblem}</div>}
            </div>

            <div className="row g-3 mb-2">
              <div className="col-12 col-md-6">
                <DateTimeField id="trip-start" label="시작" value={start} onChange={setStart} />
              </div>
              <div className="col-12 col-md-6">
                <DateTimeField id="trip-end" label="종료" value={end} onChange={setEnd} />
              </div>
            </div>
            {periodProblem && <div className="text-danger small mb-2">{periodProblem}</div>}
            {noPeriod && <div className="text-danger small mb-2">시작과 종료 날짜를 정해 주세요.</div>}

            {periodOk && (
              <div className="my-4">
                <TripCalendar startDate={startDate} endDate={endDate} places={places} />
              </div>
            )}

            {editing && (
              <section className="mb-4">
                <h2 className="h6">담긴 장소</h2>
                {places.length === 0 ? (
                  <p className="small text-muted">
                    담긴 장소가 없어요. 장소 상세 화면의 '내 일정에 추가'로 담을 수 있어요.
                  </p>
                ) : (
                  <ul className="list-group">
                    {places.map((p) => {
                      const isOutside = outside.some((o) => o.contentid === p.contentid);
                      const options = periodOk ? [...days] : [];
                      if (p.visit_date && !options.includes(p.visit_date)) options.push(p.visit_date);
                      return (
                        <li
                          key={p.contentid}
                          className="list-group-item d-flex flex-wrap align-items-center gap-2"
                        >
                          <span className="flex-grow-1 place-row-title" title={p.title}>
                            {p.title}
                          </span>
                          <select
                            className={`form-select form-select-sm place-date ${isOutside ? "is-invalid" : ""}`}
                            aria-label={`${p.title} 날짜`}
                            value={p.visit_date ?? ""}
                            onChange={(e) => setVisitDate(p.contentid, e.target.value)}
                          >
                            <option value="">날짜 미정</option>
                            {options.map((d) => (
                              <option key={d} value={d}>
                                {formatDate(d)}
                                {d < startDate || d > endDate ? " (기간 밖)" : ""}
                              </option>
                            ))}
                          </select>
                          <button
                            type="button"
                            className="btn btn-sm btn-outline-secondary"
                            onClick={() => removePlace(p.contentid)}
                          >
                            삭제
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                )}
                {outside.length > 0 && (
                  <div className="text-danger small mt-2">
                    기간 밖 날짜가 정해진 장소가 있어요 ({outside.map((p) => p.title).join(", ")}).
                    날짜를 먼저 정리해야 저장할 수 있어요.
                  </div>
                )}
              </section>
            )}

            {error && (
              <div className="alert alert-secondary" role="alert">
                <i className="bi bi-exclamation-circle me-2"></i>
                {error}
              </div>
            )}

            <div className="d-flex gap-2">
              <button type="submit" className="btn btn-secondary" disabled={saving}>
                {saving ? "저장 중..." : "저장"}
              </button>
              <button
                type="button"
                className="btn btn-outline-secondary"
                onClick={() => navigate(editing ? `/trips/${id}` : "/trips")}
              >
                취소
              </button>
            </div>
          </form>
        )}
      </main>
    </>
  );
}
