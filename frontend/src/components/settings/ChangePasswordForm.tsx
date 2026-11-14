import { CircleCheck, KeyRound } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useAuth } from "../../context/AuthContext";
import { errorMessage, MIN_PASSWORD_LENGTH } from "../../utils/validation";
import FormField from "../FormField";
import SectionCard from "../SectionCard";

type Field = "current" | "next" | "confirm";

const EMPTY: Record<Field, string> = { current: "", next: "", confirm: "" };

// Accounts created through Google have no JobFit password to change.
export default function ChangePasswordForm() {
  const { session } = useAuth();
  const identities = session?.user.identities;
  const hasPassword = !identities || identities.some((identity) => identity.provider === "email");

  if (!hasPassword) {
    return (
      <SectionCard id="password" icon={KeyRound} title="Password">
        <p className="text-sm text-gray-600">
          You sign in with Google, so there's no JobFit password to change. Manage your password in your Google
          account.
        </p>
      </SectionCard>
    );
  }

  return <PasswordForm />;
}

function PasswordForm() {
  const { changePassword } = useAuth();
  const [values, setValues] = useState(EMPTY);
  const [touched, setTouched] = useState<Partial<Record<Field, boolean>>>({});
  const [submitted, setSubmitted] = useState(false);
  const [pending, setPending] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [changed, setChanged] = useState(false);

  const errors: Record<Field, string | undefined> = {
    current: values.current ? undefined : "Enter your current password.",
    next: !values.next
      ? "Enter a new password."
      : values.next.length < MIN_PASSWORD_LENGTH
        ? `Password must be at least ${MIN_PASSWORD_LENGTH} characters.`
        : values.next === values.current
          ? "New password must be different from your current one."
          : undefined,
    confirm: !values.confirm
      ? "Confirm your new password."
      : values.confirm !== values.next
        ? "Passwords do not match."
        : undefined,
  };
  const shown = (field: Field) =>
    touched[field] || submitted ? errors[field] : undefined;

  const field = (name: Field) => ({
    type: "password",
    value: values[name],
    onChange: (event: { target: { value: string } }) => {
      setValues((current) => ({ ...current, [name]: event.target.value }));
      setChanged(false);
    },
    onBlur: () => setTouched((current) => ({ ...current, [name]: true })),
    error: shown(name),
    disabled: pending,
  });

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitted(true);
    setFormError(null);
    if (Object.values(errors).some(Boolean)) return;

    setPending(true);
    try {
      await changePassword(values.current, values.next);
      setValues(EMPTY);
      setTouched({});
      setSubmitted(false);
      setChanged(true);
    } catch (error) {
      setFormError(
        errorMessage(
          error,
          "Could not change your password. Please try again.",
        ),
      );
    } finally {
      setPending(false);
    }
  }

  return (
    <SectionCard
      id="password"
      icon={KeyRound}
      title="Change password"
      description={`Use at least ${MIN_PASSWORD_LENGTH} characters.`}
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <FormField
          {...field("current")}
          id="current-password"
          label="Current password"
          autoComplete="current-password"
        />
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            {...field("next")}
            id="new-password"
            label="New password"
            autoComplete="new-password"
          />
          <FormField
            {...field("confirm")}
            id="confirm-new-password"
            label="Confirm new password"
            autoComplete="new-password"
          />
        </div>

        {formError && (
          <p
            role="alert"
            className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700"
          >
            {formError}
          </p>
        )}

        <div className="flex flex-wrap items-center justify-end gap-3">
          <p
            role="status"
            className="mr-auto flex items-center gap-1.5 text-sm text-green-700"
          >
            {changed && (
              <>
                <CircleCheck size={16} aria-hidden /> Password updated.
              </>
            )}
          </p>
          <button
            type="submit"
            disabled={pending}
            className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {pending ? "Updating…" : "Update password"}
          </button>
        </div>
      </form>
    </SectionCard>
  );
}
