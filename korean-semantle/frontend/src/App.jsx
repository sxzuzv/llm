import { useEffect, useRef, useState } from "react";
import { api } from "./api";

export default function App() {
  const [guesses, setGuesses] = useState([]); // 서버가 돌려준 Guess들, 넣은 순서
  const [word, setWord] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [latest, setLatest] = useState(null); // 방금 넣은 단어(한 번 강조)
  const started = useRef(false);

  const finished = guesses.some((g) => g.correct);

  async function startNewGame() {
    setError("");
    try {
      await api("/api/game/new", { method: "POST" });
      setGuesses([]);
      setLatest(null);
      setWord("");
    } catch (e) {
      setError(e.message);
    }
  }

  // 페이지를 열 때 한 번 새 게임을 시작한다(새로고침 = 새 게임).
  // 개발 모드(StrictMode)는 effect를 두 번 부르므로 ref로 한 번만 부르게 막는다.
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    startNewGame();
  }, []);

  async function submit(e) {
    e.preventDefault();
    if (loading || finished) return;
    setError("");
    setLoading(true);
    try {
      const guess = await api("/api/guess", {
        method: "POST",
        body: JSON.stringify({ word }),
      });
      setGuesses((prev) => [...prev, guess]);
      setLatest(guess.word);
      setWord("");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  // 유사도 높은 순. 같으면 정답이 먼저.
  const sorted = [...guesses].sort(
    (a, b) => b.similarity - a.similarity || Number(b.correct) - Number(a.correct),
  );
  const hasOutsider = guesses.some((g) => !g.in_list);

  return (
    <div className="container py-4" style={{ maxWidth: 640 }}>
      <div className="d-flex align-items-center justify-content-between mb-3">
        <h1 className="h3 mb-0">한국어 Semantle</h1>
        <div className="d-flex align-items-center gap-3">
          <span className="text-muted">추측 {guesses.length}번</span>
          <button type="button" className="btn btn-outline-secondary btn-sm" onClick={startNewGame}>
            새 게임
          </button>
        </div>
      </div>

      <form onSubmit={submit} className="mb-1">
        <div className="input-group">
          <input
            className="form-control"
            placeholder="단어를 입력하세요"
            value={word}
            onChange={(e) => setWord(e.target.value)}
            disabled={finished || loading}
            autoFocus
          />
          <button className="btn btn-primary" type="submit" disabled={finished || loading}>
            {loading ? "확인 중..." : "추측"}
          </button>
        </div>
      </form>
      <div className="text-danger small mb-3" style={{ minHeight: "1.5em" }}>
        {error}
      </div>

      {finished && (
        <div className="alert alert-success">
          🎉 정답을 맞혔어요! 게임이 끝났어요. <b>새 게임</b>을 눌러 다시 해 보세요.
        </div>
      )}

      {guesses.length > 0 && (
        <>
          <table className="table align-middle">
            <thead>
              <tr>
                <th>단어</th>
                <th className="text-end">유사도</th>
                <th className="text-end">순위</th>
              </tr>
            </thead>
            <tbody>
              {sorted.map((g) => (
                <tr
                  key={g.word}
                  className={[
                    g.correct ? "table-success fw-bold" : "",
                    g.word === latest ? "latest-row" : "",
                  ].join(" ")}
                >
                  <td>
                    {g.correct && "✅ "}
                    {g.word}
                    {!g.in_list && " *"}
                  </td>
                  <td className="text-end">{g.similarity.toFixed(2)}</td>
                  <td className="text-end">{g.rank}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {hasOutsider && <div className="text-muted small">* 목록에 없는 단어</div>}
        </>
      )}
    </div>
  );
}
