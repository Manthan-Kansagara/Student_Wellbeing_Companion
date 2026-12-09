import { useState } from "react";
import axios from "axios";
import { Link, useSearchParams } from "react-router-dom";
import styles from "./PasswordReset.module.css";
import { API_BASE_URL } from "../api";

const API_URL = API_BASE_URL;

export default function ResetPassword() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setNotice("");
    setError("");

    if (!token) {
      setError("This password reset link is missing its token.");
      return;
    }
    if (password !== confirmPassword) {
      setError("The passwords do not match.");
      return;
    }
    if (password.length < 8) {
      setError("Use a password with at least 8 characters.");
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await axios.post(`${API_URL}/reset-password/`, {
        token,
        new_password: password,
      });
      setNotice(response.data.message);
      setPassword("");
      setConfirmPassword("");
    } catch (requestError) {
      setError(
        requestError.response?.data?.detail ||
          "We could not reset the password. Request a new link and try again."
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className={`${styles.page} flex items-center justify-center px-4 py-10`}>
      <main className="w-full max-w-md rounded-2xl border border-white/10 bg-slate-800/95 p-8 text-gray-200 shadow-2xl">
        <h1 className="mb-2 text-center text-3xl font-bold text-white">
          Set a new password
        </h1>
        <p className="mb-6 text-center text-sm text-gray-400">
          Choose a new password with at least 8 characters.
        </p>

        {notice ? (
          <div className="flex flex-col gap-5">
            <p role="status" className="rounded-lg bg-emerald-500/10 p-3 text-sm text-emerald-300">
              {notice}
            </p>
            <Link
              to="/auth"
              className="flex h-11 items-center justify-center rounded-lg bg-blue-600 font-semibold text-white hover:bg-blue-500"
            >
              Go to login
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <label className="flex flex-col gap-2 text-sm">
              New password
              <input
                type="password"
                name="new-password"
                autoComplete="new-password"
                minLength={8}
                maxLength={128}
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className="h-11 rounded-lg border border-white/10 bg-white/5 px-4 text-white outline-none focus:border-blue-400"
              />
            </label>
            <label className="flex flex-col gap-2 text-sm">
              Confirm new password
              <input
                type="password"
                name="confirm-password"
                autoComplete="new-password"
                minLength={8}
                maxLength={128}
                required
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                className="h-11 rounded-lg border border-white/10 bg-white/5 px-4 text-white outline-none focus:border-blue-400"
              />
            </label>

            {error && (
              <p role="alert" className="rounded-lg bg-red-500/10 p-3 text-sm text-red-300">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={isSubmitting}
              className="h-11 rounded-lg bg-blue-600 font-semibold text-white hover:bg-blue-500 disabled:cursor-wait disabled:opacity-60"
            >
              {isSubmitting ? "Updating…" : "Reset password"}
            </button>
          </form>
        )}

        {!notice && (
          <p className="mt-6 text-center text-sm text-gray-400">
            <Link to="/forgot-password" className="font-medium text-blue-400 hover:text-blue-300">
              Request another reset link
            </Link>
          </p>
        )}
      </main>
    </div>
  );
}
