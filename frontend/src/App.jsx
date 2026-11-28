import { Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import Footer from "./components/Footer.jsx";
import Landing from "./pages/Landing.jsx";
import ComingSoon from "./pages/ComingSoon.jsx";
import Answer from "./pages/Answer.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Questions from "./pages/Questions.jsx";
import Evaluator from "./pages/Evaluator.jsx";

// Page layout: navbar on top, routed page in the middle, footer at the bottom.
// Only the landing page is built so far; the other routes are placeholders.
export default function App() {
  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-800">
      <Navbar />
      <main className="flex-1">
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/questions" element={<Questions />} />
          <Route path="/questions/:id" element={<Answer />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/evaluator" element={<Evaluator />} />
          <Route path="*" element={<ComingSoon title="Page not found" />} />
        </Routes>
      </main>
      <Footer />
    </div>
  );
}
