import { useEffect, useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";
import { API_BASE_URL } from "../api";

const Profile = () => {
  const [profile, setProfile] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    let isMounted = true;

    axios
      .get(`${API_BASE_URL}/user/`, { withCredentials: true })
      .then(({ data }) => {
        if (isMounted) setProfile(data);
      })
      .catch((requestError) => {
        if (!isMounted) return;
        if (requestError.response?.status === 401) {
          navigate("/auth", { replace: true });
          return;
        }
        setError("Could not load your profile. Please try again.");
      })
      .finally(() => {
        if (isMounted) setIsLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [navigate]);

  return (
    <main className="min-h-[90vh] bg-gradient-to-br from-blue-100 to-purple-200 px-4 pb-10 text-gray-700 dark:from-gray-800 dark:to-gray-950 dark:text-gray-300">
      <h1 className="bg-gradient-to-r from-yellow-600 via-pink-600 to-blue-600 bg-clip-text pb-5 pt-6 text-center text-2xl font-semibold text-transparent dark:from-yellow-500 dark:via-pink-500 dark:to-blue-500">
        Your Profile
      </h1>

      <section className="mx-auto w-full max-w-xl rounded-2xl border border-white/50 bg-white/70 p-6 shadow-lg dark:border-white/10 dark:bg-gray-900/60">
        {isLoading && (
          <p role="status" className="py-6 text-center text-gray-600 dark:text-gray-300">
            Loading your profile…
          </p>
        )}

        {error && (
          <p role="alert" className="py-6 text-center text-red-600 dark:text-red-400">
            {error}
          </p>
        )}

        {profile && !isLoading && (
          <dl className="divide-y divide-gray-200 dark:divide-gray-700">
            <div className="grid gap-1 py-4 sm:grid-cols-[180px_1fr] sm:gap-4">
              <dt className="font-medium text-gray-500 dark:text-gray-400">Username</dt>
              <dd className="break-all text-gray-900 dark:text-white">{profile.username}</dd>
            </div>
            <div className="grid gap-1 py-4 sm:grid-cols-[180px_1fr] sm:gap-4">
              <dt className="font-medium text-gray-500 dark:text-gray-400">Recovery email</dt>
              <dd className="break-all text-gray-900 dark:text-white">
                {profile.email || "No recovery email is linked to this account."}
              </dd>
            </div>
          </dl>
        )}
      </section>
    </main>
  );
};

export default Profile;
