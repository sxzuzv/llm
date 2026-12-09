import { Link, NavLink } from 'react-router';
import { useFavorites } from "../hooks/useFavorites.jsx";

export default function Navbar() {
  const { count } = useFavorites();
  const linkClass = ({ isActive }) => "nav-link" + (isActive ? " active" : "");

  return (
    <nav className="navbar navbar-expand bg-body-tertiary border-bottom">
      <div className="container">
        <Link to="/" className="navbar-brand">
          <i className="bi bi-compass me-2"></i>trip-mate
        </Link>
        <ul className="navbar-nav ms-auto">
          <li className="nav-item">
            <NavLink to="/places" className={linkClass}>
              장소
            </NavLink>
          </li>
          <li className="nav-item">
            <NavLink to="/trips" className={linkClass}>
              일정
            </NavLink>
          </li>
          <li className="nav-item">
            <NavLink to="/chat" className={linkClass}>
              채팅
            </NavLink>
          </li>
          <li className="nav-item">
            <NavLink to="/favorites" className={linkClass}>
              <i className="bi bi-heart-fill text-danger me-1"></i>찜
              <span className="badge text-bg-secondary ms-1">{count}</span>
            </NavLink>
          </li>
        </ul>
      </div>
    </nav>
  );
}
