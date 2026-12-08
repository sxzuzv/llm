import { useEffect, useRef, useState } from "react";
import { api } from "./api";

const MAX_HINTS = 5; // 서버(game.MAX_HINTS)와 같은 값

export default function App() {
  const [guesses, setGuesses] = useState([]); // 서버가 돌려준 Guess들, 넣은 순서
  const [word, setWord] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [latest, setLatest] = useState(null); // 방금 넣은 단어(한 번 강조)
  const [hints, setHints] = useState([]); // 받은 힌트 문장들(쌓인다)
  const [hintLoading, setHintLoading] = useState(false);
  const [hintError, setHintError] = useState("");
  const [revealedAnswer, setRevealedAnswer] = useState(null); // 포기해서 알게 된 정답
  const [confirmingGiveUp, setConfirmingGiveUp] = useState(false); // "정말 포기할까요?" 표시 중
  const [givingUp, setGivingUp] = useState(false);
  const started = useRef(false);

  const solved = guesses.some((g) => g.correct);
  const gaveUp = revealedAnswer !== null;
  const finished = solved || gaveUp; // 끝난 뒤에는 입력 · 힌트 · 포기가 막힌다
  const hintsLeft = MAX_HINTS - hints.length;

  async function startNewGame() {
    setError("");
    try {
      await api("/api/game/new", { method: "POST" });
      setGuesses([]);
      setLatest(null);
      setWord("");
      setHints([]);
      setHintError("");
      setRevealedAnswer(null);
      setConfirmingGiveUp(false);
    } catch (e) {
      setError(e.message);
    }
  }

  // 화면에서 "정말 포기할까요?"를 확인한 뒤에만 부른다.
  async function giveUp() {
    if (givingUp || finished) return;
    setError("");
    setGivingUp(true);
    try {
      const { answer } = await api("/api/give-up", { method: "POST" });
      setRevealedAnswer(answer);
    } catch (e) {
      setError(e.message);
    } finally {
      setConfirmingGiveUp(false);
      setGivingUp(false);
    }
  }

  async function getHint() {
    if (hintLoading || finished || hintsLeft <= 0) return;
    setHintError("");
    setHintLoading(true);
    try {
      const { hint } = await api("/api/hint", { method: "POST" });
      setHints((prev) => [...prev, hint]);
    } catch (e) {
      setHintError(e.message);
    } finally {
      setHintLoading(false);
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

      {solved && (
        <div className="alert alert-success">
          🎉 정답을 맞혔어요! 게임이 끝났어요. <b>새 게임</b>을 눌러 다시 해 보세요.
        </div>
      )}
      {gaveUp && (
        <div className="alert alert-secondary">
          포기했어요. 정답은 <b>{revealedAnswer}</b>였어요. <b>새 게임</b>을 눌러 다시 해 보세요.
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

      <div className="mt-4">
        <div className="d-flex align-items-center gap-2">
          <button
            type="button"
            className="btn btn-outline-primary btn-sm"
            onClick={getHint}
            disabled={finished || hintLoading || hintsLeft <= 0}
          >
            {hintLoading ? "불러오는 중..." : `힌트 (${hints.length}/${MAX_HINTS})`}
          </button>
          {!confirmingGiveUp ? (
            <button
              type="button"
              className="btn btn-outline-danger btn-sm"
              onClick={() => setConfirmingGiveUp(true)}
              disabled={finished || hintLoading || loading}
            >
              포기
            </button>
          ) : (
            <span className="d-flex align-items-center gap-2">
              <span className="small">정말 포기할까요?</span>
              <button
                type="button"
                className="btn btn-danger btn-sm"
                onClick={giveUp}
                disabled={givingUp}
              >
                {givingUp ? "확인 중..." : "포기하기"}
              </button>
              <button
                type="button"
                className="btn btn-outline-secondary btn-sm"
                onClick={() => setConfirmingGiveUp(false)}
                disabled={givingUp}
              >
                취소
              </button>
            </span>
          )}
        </div>
        {hintError && <div className="text-danger small mt-2">{hintError}</div>}
        {hints.map((h, i) => (
          <div key={i} className="alert alert-info py-2 mt-2 mb-0">
            💡 {h}
          </div>
        ))}
      </div>
    </div>
  );
}
