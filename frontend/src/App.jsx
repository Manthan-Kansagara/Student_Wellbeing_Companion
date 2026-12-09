import { BrowserRouter as Router, Route, Routes, useLocation } from "react-router-dom";
import Home from "./components/Home";
import AuthForm from "./components/AuthForm";
import NotFound from "./components/NotFound";
import Profile from "./components/Profile";
import Bot from "./components/Bot";
import ForgotPassword from "./components/ForgotPassword";
import ResetPassword from "./components/ResetPassword";
import NavBar from "./components/NavBar";

const authOnlyPaths = new Set([
  "/",
  "/auth",
  "/forgot-password",
  "/reset-password",
]);

function AppRoutes() {
  const { pathname } = useLocation();
  const showNavBar = !authOnlyPaths.has(pathname);

  return (
    <>
      {showNavBar && <NavBar />}
      <Routes>
        <Route path="/" element={<AuthForm />} />
        <Route path="/auth" element={<AuthForm />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/bot" element={<Bot />} />
        <Route path="/home" element={<Home />} />

        <Route path="/*" element={<NotFound />} />
      </Routes>
    </>
  );
}

export default function App() {
  return (
    <Router>
      <AppRoutes />
    </Router>
  );
}
