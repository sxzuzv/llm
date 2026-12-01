import { useEffect, useState } from "react";

const DELAY = 300; // 글자를 멈추고 이 시간(ms)이 지나면 자동 검색

export default function SearchBar({ value, onSearch }) {
  const [text, setText] = useState(value);
  const [prevValue, setPrevValue] = useState(value);

  // 뒤로 가기 등으로 주소의 검색어가 바뀌면 입력창도 맞춘다.
  // (직접 친 글자가 주소에 반영된 경우는 건드리지 않는다 — 입력 중 커서가 튀지 않게)
  if (value !== prevValue) {
    setPrevValue(value);
    if (value !== text.trim()) setText(value);
  }

  // 입력 도중 자동 검색: 멈춘 뒤 DELAY 후 한 번만. 비우면 전체 목록이 나온다.
  useEffect(() => {
    const keyword = text.trim();
    if (keyword === value) return;
    const timer = setTimeout(() => onSearch(keyword), DELAY);
    return () => clearTimeout(timer);
  }, [text, value, onSearch]);

  // 엔터와 검색 버튼은 기다리지 않고 바로 검색한다
  function submit(e) {
    e.preventDefault();
    onSearch(text.trim());
  }

  return (
    <div className="search-area mb-4">
      <div className="walker-track" aria-hidden="true">
        <span className="walker">✈️👋🏻</span>
      </div>
      <form className="input-group" onSubmit={submit} role="search">
        <input
          type="search"
          className="form-control"
          placeholder="장소 이름, 주소, 카테고리로 검색"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <button className="btn btn-secondary" type="submit">
          <i className="bi bi-search me-1"></i>검색
        </button>
      </form>
    </div>
  );
}
