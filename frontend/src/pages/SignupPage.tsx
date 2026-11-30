import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthCard from "../components/AuthCard";
import FormField from "../components/FormField";
import GoogleButton, { OrDivider } from "../components/auth/GoogleButton";
import { useAuth } from "../context/AuthContext";
import {
  errorMessage,
  MIN_PASSWORD_LENGTH,
  validateEmail,
} from "../utils/validation";
import { clearOAuthError, readOAuthError } from "../utils/oauthError";

type Field = "email" | "password" | "confirmPassword";

export default function SignupPage() {
  const { signUp, signInWithGoogle } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [touched, setTouched] = useState<Record<Field, boolean>>({
    email: false,
    password: false,
    confirmPassword: false,
  });
  const [submitted, setSubmitted] = useState(false);
  const [pending, setPending] = useState(false);
  const [formError, setFormError] = useState<string | null>(readOAuthError);
  const [googlePending, setGooglePending] = useState(false);

  useEffect(() => {
    if (readOAuthError()) clearOAuthError();

    // Coming back from Google with the Back button can restore this page from the
    // browser cache with the button still saying "Redirecting"; reset it.
    const resetGoogle = (event: PageTransitionEvent) => {
      if (event.persisted) setGooglePending(false);
    };
    window.addEventListener("pageshow", resetGoogle);
    return () => window.removeEventListener("pageshow", resetGoogle);
  }, []);
  const [confirmationSentTo, setConfirmationSentTo] = useState<string | null>(
    null,
  );

  const errors: Record<Field, string | undefined> = {
    email: validateEmail(email),
    password: !password
      ? "Password is required."
      : password.length < MIN_PASSWORD_LENGTH
        ? `Password must be at least ${MIN_PASSWORD_LENGTH} characters.`
        : undefined,
    confirmPassword: !confirmPassword
      ? "Confirm your password."
      : confirmPassword !== password
        ? "Passwords do not match."
        : undefined,
  };
  const shown = (field: Field) =>
    touched[field] || submitted ? errors[field] : undefined;
  const markTouched = (field: Field) => () =>
    setTouched((t) => ({ ...t, [field]: true }));

  async function handleGoogle() {
    setFormError(null);
    setGooglePending(true);
    try {
      await signInWithGoogle();
    } catch (error) {
      setFormError(errorMessage(error));
      setGooglePending(false);
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitted(true);
    setFormError(null);
    if (errors.email || errors.password || errors.confirmPassword) return;

    setPending(true);
    try {
      const { needsConfirmation } = await signUp(email.trim(), password);
      if (needsConfirmation) {
        setConfirmationSentTo(email.trim());
        setPending(false);
      } else {
        navigate("/", { replace: true });
      }
    } catch (error) {
      setFormError(errorMessage(error));
      setPending(false);
    }
  }

  const footer = (
    <>
      Already have an account?{" "}
      <Link to="/login" className="font-bold text-navy underline">
        Log in
      </Link>
    </>
  );

  const switchLink = { prompt: "Have an account?", to: "/login", label: "Log in" };

  if (confirmationSentTo) {
    return (
      <AuthCard title="Check your email" footer={footer} switchLink={switchLink}>
        <p className="text-sm text-ink-2">
          We sent a confirmation link to{" "}
          <span className="font-bold">{confirmationSentTo}</span>. Confirm
          your account, then log in.
        </p>
      </AuthCard>
    );
  }

  return (
    <AuthCard title="Create your account" footer={footer} switchLink={switchLink}>
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <FormField
          id="email"
          label="Email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onBlur={markTouched("email")}
          error={shown("email")}
        />
        <FormField
          id="password"
          label="Password"
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          onBlur={markTouched("password")}
          error={shown("password")}
        />
        <FormField
          id="confirmPassword"
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          onBlur={markTouched("confirmPassword")}
          error={shown("confirmPassword")}
        />

        {formError && (
          <p
            role="alert"
            className="rounded-xl bg-red-50 px-3.5 py-2.5 text-sm text-red-700"
          >
            {formError}
          </p>
        )}

        <button
          type="submit"
          disabled={pending || googlePending}
          className="inline-flex min-h-12 w-full items-center justify-center rounded-full bg-navy px-5 text-[15px] font-bold text-white hover:bg-navy-deep disabled:cursor-not-allowed disabled:opacity-60"
        >
          {pending ? "Creating account…" : "Sign up"}
        </button>
      </form>
      <OrDivider />
      <GoogleButton
        label="Sign up with Google"
        onClick={handleGoogle}
        pending={googlePending}
        disabled={pending}
      />
    </AuthCard>
  );
}
