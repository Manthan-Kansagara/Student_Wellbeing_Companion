import React, { useEffect, useRef, useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import axios from "axios";
import { API_BASE_URL } from "../api";

const NavBar = () => {
  const navigate = useNavigate();
  const [isOpen, setIsOpen] = useState(false);
  const profileMenuRef = useRef(null);
  const [theme, setTheme] = useState(() => {
    const storedTheme = localStorage.getItem("theme");
    if (storedTheme !== "dark" && storedTheme !== "light") {
      return "dark";
    }
    return storedTheme;
  });

  const handleLogout = async () => {
    window.speechSynthesis?.cancel();
    window.dispatchEvent(new Event("app:logout"));
    try {
      await axios.post(`${API_BASE_URL}/logout/`, {}, { withCredentials: true });
    } catch (error) {
      console.error("Logout failed:", error);
    } finally {
      setIsOpen(false);
      navigate("/auth");
    }
  };
  useEffect(() => {
    if (theme === "dark") {
      document.documentElement.classList.add("dark");
      document.documentElement.classList.remove("light");
    } else {
      document.documentElement.classList.add("light");
      document.documentElement.classList.remove("dark");
    }
    localStorage.setItem("theme", theme);
  }, [theme]);

  useEffect(() => {
    const closeOnEscape = (event) => {
      if (event.key === "Escape") setIsOpen(false);
    };
    const closeOnOutsideClick = (event) => {
      if (!profileMenuRef.current?.contains(event.target)) setIsOpen(false);
    };

    document.addEventListener("keydown", closeOnEscape);
    document.addEventListener("mousedown", closeOnOutsideClick);
    return () => {
      document.removeEventListener("keydown", closeOnEscape);
      document.removeEventListener("mousedown", closeOnOutsideClick);
    };
  }, []);

  return (
    <>
      <nav
        className="sticky top-0 z-40 h-[8vh] w-full md:h-[10vh] flex flex-row justify-between items-center px-5
          bg-blue-50 text-gray-700
          dark:bg-gradient-to-b dark:from-gray-900 dark:to-gray-800 dark:text-gray-300 gap-6"
      >
        <div className="flex items-center gap-5">
          

          <NavLink
            to="/home"
            className="bg-clip-text text-transparent font-bold text-xl
            bg-gradient-to-r from-blue-400 to-blue-900
            dark:bg-gradient-to-r dark:from-gray-200 dark:to-blue-500 
            transition-all duration-300 ease-in-out hover:tracking-[1px] tracking-[0.5px] hover:scale-110"
          >
            ChatBot
          </NavLink>
        </div>
        <div className="flex items-center gap-5">
          <button
            onClick={() =>
              setTheme((prevTheme) => (prevTheme === "dark" ? "light" : "dark"))
            }
            className="cursor-pointer flex items-center bg-blue-500/40 dark:bg-blue-500/20 rounded-full p-0.5 transition-all duration-300 ease-in-out"
          >
            <svg
              width={`${theme === "light" ? 22 : 15}`}
              height={`${theme === "light" ? 22 : 15}`}
              className={`p-0.5 rounded-full transition-all duration-300 ease-in-out transform ${
                theme === "light"
                  ? "bg-gradient-to-br from-blue-500 to-blue-900 text-white scale-100 opacity-100"
                  : "text-white/40 scale-60 opacity-0"
              }`}
            >
              <use xlinkHref="/icons.svg#sun-icon"></use>
            </svg>
            <svg
              width={`${theme === "dark" ? 22 : 15}`}
              height={`${theme === "dark" ? 22 : 15}`}
              className={`p-0.5 rounded-full transition-all duration-300 ease-in-out transform ${
                theme === "dark"
                  ? "bg-gradient-to-br from-blue-500/80 to-blue-900 text-white scale-100 opacity-100"
                  : "text-white/90 scale-60 opacity-0"
              }`}
            >
              <use xlinkHref="/icons.svg#moon-icon"></use>
            </svg>
          </button>

          <div
            ref={profileMenuRef}
            className="relative z-50 flex shrink-0 items-center"
            onMouseEnter={() => setIsOpen(true)}
            onMouseLeave={() => setIsOpen(false)}
          >
            <button
              type="button"
              aria-label="Open profile menu"
              aria-haspopup="menu"
              aria-expanded={isOpen}
              onFocus={() => setIsOpen(true)}
              onClick={() => setIsOpen(true)}
              className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-blue-800 text-white shadow-sm outline-none ring-blue-300 focus-visible:ring-2"
            >
              U
            </button>

            {isOpen && (
              <div
                role="menu"
                className="absolute right-0 top-full z-50 w-40 overflow-hidden rounded-lg border border-gray-200 bg-white text-gray-700 shadow-xl dark:border-gray-700 dark:bg-gray-800 dark:text-gray-200"
              >
                <button
                  role="menuitem"
                  onClick={() => {
                    setIsOpen(false);
                    navigate("/profile");
                  }}
                  className="w-full px-4 py-2.5 text-left transition-colors hover:bg-blue-500/10 focus:bg-blue-500/10 focus:outline-none"
                >
                  Profile
                </button>
                <button
                  role="menuitem"
                  onClick={handleLogout}
                  className="w-full px-4 py-2.5 text-left text-red-500 transition-colors hover:bg-red-500/10 focus:bg-red-500/10 focus:outline-none"
                >
                  Logout
                </button>
              </div>
            )}
          </div>
        </div>
      </nav>
    </>
  );
};

export default NavBar;
