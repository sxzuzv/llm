import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";

export default function NavBar() {
  const [open, setOpen] = useState(false); // 메뉴 토글
  const menuRef = useRef(null);

  // 메뉴 바깥을 누르면 닫는다
  useEffect(() => {
    if (!open) return;
    function close(e) {
      if (menuRef.current && !menuRef.current.contains(e.target)) setOpen(false);
    }
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);

  return (
    <nav className="navbar bg-white border-bottom sticky-top">
      <div className="container">
        <Link to="/" className="navbar-brand fw-semibold text-body">
          <i className="bi bi-compass me-1"></i>trip-mate
        </Link>

        {/* 우측: 메뉴 아이콘(토글) + 프로필. 좁은 화면에서도 접히지 않는다 */}
        <div className="d-flex align-items-center gap-3">
          <div className="dropdown" ref={menuRef}>
            <button
              type="button"
              className="btn btn-link text-body p-0"
              aria-label="메뉴"
              aria-expanded={open}
              onClick={() => setOpen(!open)}
            >
              <i className="bi bi-list fs-3"></i>
            </button>
            <ul className={`dropdown-menu dropdown-menu-end ${open ? "show" : ""}`}>
              <li>
                <Link to="/trips" className="dropdown-item" onClick={() => setOpen(false)}>
                  내 일정
                </Link>
                <Link to="/search" className="dropdown-item" onClick={() => setOpen(false)}>
                  🆕 유사도 기반 검색
                </Link>
                <Link to="/plan" className="dropdown-item" onClick={() => setOpen(false)}>
                  🆕 AI 일정
                </Link>
                <Link to="/chat" className="dropdown-item" onClick={() => setOpen(false)}>
                  🆕 챗봇
                </Link>
              </li>
            </ul>
          </div>
          <div className="d-flex align-items-center gap-2">
            <i className="bi bi-person-circle fs-4 text-secondary"></i>
            {/* 로그인이 없으므로 이름 칸은 비워 둔다 */}
            <span className="profile-name"></span>
          </div>
        </div>
      </div>
    </nav>
  );
}
