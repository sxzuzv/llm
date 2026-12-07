import { Route, Routes } from "react-router";
import Home from "./routes/Home.jsx";
import PlaceDetail from "./routes/PlaceDetail.jsx";
import TripForm from "./routes/TripForm.jsx";
import TripList from "./routes/TripList.jsx";
import TripView from "./routes/TripView.jsx";
import Chat from "./routes/Chat.jsx";
import Plan from "./routes/Plan.jsx";
import Search from "./routes/Search.jsx";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/places/:contentid" element={<PlaceDetail />} />
      <Route path="/trips" element={<TripList />} />
      <Route path="/trips/new" element={<TripForm />} />
      <Route path="/trips/:id" element={<TripView />} />
      <Route path="/trips/:id/edit" element={<TripForm />} />
      <Route path="/chat" element={<Chat />} />
      <Route path="/plan" element={<Plan />} />
      <Route path="/search" element={<Search />} />
    </Routes>
  );
}
