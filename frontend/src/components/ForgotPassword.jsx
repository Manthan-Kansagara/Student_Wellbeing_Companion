import { useEffect, useState } from "react";
import axios from "axios";
import { Link } from "react-router-dom";
import styles from "./PasswordReset.module.css";
import { API_BASE_URL } from "../api";

const API_URL = API_BASE_URL;

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [account, setAccount] = useState(null);
  const [recoveryEmail, setRecoveryEmail] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [accountNotice, setAccountNotice] = useState("");
  const [accountError, setAccountError] = useState("");
  const [isSavingEmail, setIsSavingEmail] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    let isMounted = true;
    axios
      .get(`${API_URL}/user/`, { withCredentials: true })
      .then(({ data }) => {
        if (!isMounted) return;
        setAccount(data);
        if (data.email) {
          setEmail(data.email);
          setRecoveryEmail(data.email);
        }
      })
      .catch(() => {
        // The reset form also works when the visitor is signed out.
      });
    return () => {
      isMounted = false;
    };
  }, []);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setNotice("");
    setError("");
    setIsSubmitting(true);

    try {
      const response = await axios.post(`${API_URL}/forgot-password/`, {
        email: email.trim(),
      });
      setNotice(response.data.message);
    } catch (requestError) {
      setError(
        requestError.response?.data?.detail ||
          "We could not process the request. Please try again."
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSaveRecoveryEmail = async (event) => {
    event.preventDefault();
    setAccountNotice("");
    setAccountError("");
    setIsSavingEmail(true);

    try {
      const response = await axios.put(
        `${API_URL}/user/recovery-email/`,
        { email: recoveryEmail.trim(), current_password: currentPassword },
        { withCredentials: true }
      );
      setAccountNotice(response.data.message);
      setAccount((current) => ({ ...current, email: recoveryEmail.trim() }));
      setEmail(recoveryEmail.trim());
      setCurrentPassword("");
    } catch (requestError) {
      setAccountError(
        requestError.response?.data?.detail ||
          "Could not save the recovery email. Please try again."
      );
    } finally {
      setIsSavingEmail(false);
    }
  };

  return (
    <div className={`${styles.page} flex items-center justify-center px-4 py-10`}>
      <main className="w-full max-w-md rounded-2xl border border-white/10 bg-slate-800/95 p-8 text-gray-200 shadow-2xl">
        <h1 className="mb-2 text-center text-3xl font-bold text-white">
          Forgot password?
        </h1>
        <p className="mb-6 text-center text-sm text-gray-400">
          Enter the email address linked to your account and we’ll send a reset link.
        </p>

        {account && !account.email && (
          <section className="mb-6 rounded-xl border border-white/10 bg-white/5 p-4">
            <h2 className="mb-1 font-semibold text-white">Add a recovery email</h2>
            <p className="mb-3 text-xs text-gray-400">
              This signed-in account has no email yet. Confirm your current password to add one.
            </p>
            <form onSubmit={handleSaveRecoveryEmail} className="flex flex-col gap-3">
              <input
                type="email"
                aria-label="Recovery email"
                autoComplete="email"
                required
                maxLength={254}
                value={recoveryEmail}
                onChange={(event) => setRecoveryEmail(event.target.value)}
                placeholder="Email address"
                className="h-10 rounded-lg border border-white/10 bg-slate-900 px-3 text-white outline-none focus:border-blue-400"
              />
              <input
                type="password"
                aria-label="Current password"
                autoComplete="current-password"
                required
                minLength={8}
                maxLength={128}
                value={currentPassword}
                onChange={(event) => setCurrentPassword(event.target.value)}
                placeholder="Current password"
                className="h-10 rounded-lg border border-white/10 bg-slate-900 px-3 text-white outline-none focus:border-blue-400"
              />
              {accountNotice && (
                <p role="status" className="text-sm text-emerald-300">{accountNotice}</p>
              )}
              {accountError && (
                <p role="alert" className="text-sm text-red-300">{accountError}</p>
              )}
              <button
                type="submit"
                disabled={isSavingEmail}
                className="h-10 rounded-lg border border-blue-400/40 text-sm font-medium text-blue-300 hover:bg-blue-500/10 disabled:opacity-60"
              >
                {isSavingEmail ? "Saving…" : "Save recovery email"}
              </button>
            </form>
          </section>
        )}

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <label className="flex flex-col gap-2 text-sm">
            Email address
            <input
              type="email"
              name="email"
              autoComplete="email"
              required
              maxLength={254}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="h-11 rounded-lg border border-white/10 bg-white/5 px-4 text-white outline-none focus:border-blue-400"
            />
          </label>

          {notice && (
            <p role="status" className="rounded-lg bg-emerald-500/10 p-3 text-sm text-emerald-300">
              {notice}
            </p>
          )}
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
            {isSubmitting ? "Sending…" : "Send reset link"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-gray-400">
          Remembered your password?{" "}
          <Link to="/auth" className="font-medium text-blue-400 hover:text-blue-300">
            Back to login
          </Link>
        </p>
      </main>
    </div>
  );
}
