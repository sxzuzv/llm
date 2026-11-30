import { Link } from "react-router";

export default function NavBar() {
  return (
    <nav className="navbar bg-white border-bottom sticky-top">
      <div className="container">
        <Link to="/" className="navbar-brand fw-semibold text-body">
          <i className="bi bi-compass me-1"></i>trip-mate
        </Link>

        {/* 우측: 메뉴 아이콘(아직 동작 없음) + 프로필. 좁은 화면에서도 접히지 않는다 */}
        <div className="d-flex align-items-center gap-3">
          <button type="button" className="btn btn-link text-body p-0" aria-label="메뉴">
            <i className="bi bi-list fs-3"></i>
          </button>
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
