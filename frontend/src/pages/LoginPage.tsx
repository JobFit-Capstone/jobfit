import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthCard from "../components/AuthCard";
import FormField from "../components/FormField";
import GoogleButton, { OrDivider } from "../components/auth/GoogleButton";
import { useAuth } from "../context/AuthContext";
import { errorMessage, validateEmail } from "../utils/validation";
import { clearOAuthError, readOAuthError } from "../utils/oauthError";

type Field = "email" | "password";

export default function LoginPage() {
  const { signIn, signInWithGoogle } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [touched, setTouched] = useState<Record<Field, boolean>>({
    email: false,
    password: false,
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

  const errors: Record<Field, string | undefined> = {
    email: validateEmail(email),
    password: password ? undefined : "Password is required.",
  };
  const shown = (field: Field) =>
    touched[field] || submitted ? errors[field] : undefined;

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
    if (errors.email || errors.password) return;

    setPending(true);
    try {
      await signIn(email.trim(), password);
      navigate("/", { replace: true });
    } catch (error) {
      setFormError(errorMessage(error));
      setPending(false);
    }
  }

  return (
    <AuthCard
      title="Log in"
      switchLink={{ prompt: "New to JobFit?", to: "/signup", label: "Create an account" }}
      footer={
        <>
          Don't have an account?{" "}
          <Link to="/signup" className="font-bold text-navy underline">
            Sign up
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <FormField
          id="email"
          label="Email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onBlur={() => setTouched((t) => ({ ...t, email: true }))}
          error={shown("email")}
        />
        <FormField
          id="password"
          label="Password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          onBlur={() => setTouched((t) => ({ ...t, password: true }))}
          error={shown("password")}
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
          {pending ? "Logging in…" : "Log in"}
        </button>
      </form>
      <OrDivider />

      <GoogleButton
        label="Continue with Google"
        onClick={handleGoogle}
        pending={googlePending}
        disabled={pending}
      />
    </AuthCard>
  );
}
