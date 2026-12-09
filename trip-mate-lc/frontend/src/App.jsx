import { Navigate, Route, Routes } from 'react-router';
import Navbar from "./components/Navbar.jsx";
import { useFavorites } from "./hooks/useFavorites.jsx";
import Favorites from "./routes/Favorites.jsx";
import PlaceDetail from "./routes/PlaceDetail.jsx";
import PlaceList from "./routes/PlaceList.jsx";
import TripDetail from "./routes/TripDetail.jsx";
import TripList from "./routes/TripList.jsx";
import Chat from './routes/Chat.jsx'

export default function App() {
  const { error } = useFavorites();

  return (
    <>
      <Navbar />
      {error && (
        <div className="container pt-3">
          <div className="alert alert-danger mb-0">{error}</div>
        </div>
      )}
      <Routes>
        <Route path="/" element={<Navigate to="/places" replace />} />
        <Route path="/places" element={<PlaceList />} />
        <Route path="/places/:contentid" element={<PlaceDetail />} />
        <Route path="/favorites" element={<Favorites />} />
        <Route path="/trips" element={<TripList />} />
        <Route path="/trips/:id" element={<TripDetail />} />
        <Route path="/chat" element={<Chat />} />
      </Routes>
    </>
  );
}
