import { CircleCheck, UserRound } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useAuth } from "../../context/AuthContext";
import { updateProfile } from "../../services/api";
import type { Profile, ProfileField, ProfileUpdate } from "../../types/api";
import {
  errorMessage,
  validatePhone,
  validateUrl,
  withHttps,
} from "../../utils/validation";
import FormField from "../FormField";
import SectionCard from "../SectionCard";

const FIELDS: ProfileField[] = [
  "first_name",
  "last_name",
  "phone",
  "location",
  "linkedin_url",
  "portfolio_url",
];
const URL_FIELDS: ProfileField[] = ["linkedin_url", "portfolio_url"];

type Values = Record<ProfileField, string>;

function toValues(profile: Profile): Values {
  return Object.fromEntries(
    FIELDS.map((field) => [field, profile[field] ?? ""]),
  ) as Values;
}

interface PersonalInfoFormProps {
  profile: Profile;
  email: string;
  onSaved: (profile: Profile) => void;
}

export default function PersonalInfoForm({
  profile,
  email,
  onSaved,
}: PersonalInfoFormProps) {
  const { updateDisplayName } = useAuth();
  const [values, setValues] = useState<Values>(() => toValues(profile));
  const [touched, setTouched] = useState<
    Partial<Record<ProfileField, boolean>>
  >({});
  const [submitted, setSubmitted] = useState(false);
  const [pending, setPending] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const savedValues = toValues(profile);
  const changes: ProfileUpdate = Object.fromEntries(
    FIELDS.filter((field) => values[field].trim() !== savedValues[field]).map(
      (field) => [field, values[field].trim()],
    ),
  );
  const dirty = Object.keys(changes).length > 0;

  const errors: Partial<Record<ProfileField, string>> = {
    phone: validatePhone(values.phone),
    linkedin_url: validateUrl(values.linkedin_url),
    portfolio_url: validateUrl(values.portfolio_url),
  };
  const shown = (field: ProfileField) =>
    touched[field] || submitted ? errors[field] : undefined;

  function update(field: ProfileField, value: string) {
    setValues((current) => ({ ...current, [field]: value }));
    setSaved(false);
  }

  function blur(field: ProfileField) {
    const normalized = URL_FIELDS.includes(field)
      ? withHttps(values[field])
      : values[field];
    if (normalized !== values[field]) update(field, normalized);
    setTouched((current) => ({ ...current, [field]: true }));
  }

  function reset() {
    setValues(savedValues);
    setTouched({});
    setSubmitted(false);
    setFormError(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitted(true);
    setFormError(null);
    if (!dirty || Object.values(errors).some(Boolean)) return;

    setPending(true);
    try {
      const updated = await updateProfile(changes);
      onSaved(updated);
      setValues(toValues(updated));
      setTouched({});
      setSubmitted(false);
      setSaved(true);
      if ("first_name" in changes || "last_name" in changes) {
        // The profile is already saved; a failure here only leaves the header name stale.
        updateDisplayName(updated.full_name).catch(() => undefined);
      }
    } catch (error) {
      setFormError(
        errorMessage(error, "Could not save your profile. Please try again."),
      );
    } finally {
      setPending(false);
    }
  }

  const field = (name: ProfileField) => ({
    id: `profile-${name}`,
    value: values[name],
    onChange: (event: { target: { value: string } }) =>
      update(name, event.target.value),
    onBlur: () => blur(name),
    error: shown(name),
    disabled: pending,
  });

  return (
    <SectionCard
      id="personal-info"
      icon={UserRound}
      title="Personal information"
      description="Shown on your profile and used to fill in applications."
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            {...field("first_name")}
            label="First name"
            autoComplete="given-name"
            maxLength={100}
          />
          <FormField
            {...field("last_name")}
            label="Last name"
            autoComplete="family-name"
            maxLength={100}
          />
          <FormField
            id="profile-email"
            label="Email"
            type="email"
            value={email}
            readOnly
            hint="This is your sign-in email and can't be changed here."
          />
          <FormField
            {...field("phone")}
            label="Phone"
            type="tel"
            autoComplete="tel"
            maxLength={30}
            placeholder="(555) 123-4567"
          />
          <div className="sm:col-span-2">
            <FormField
              {...field("location")}
              label="Location"
              autoComplete="address-level2"
              maxLength={120}
              placeholder="City, State"
            />
          </div>
          <FormField
            {...field("linkedin_url")}
            label="LinkedIn"
            type="url"
            inputMode="url"
            maxLength={300}
            placeholder="https://linkedin.com/in/your-name"
          />
          <FormField
            {...field("portfolio_url")}
            label="Portfolio or website"
            type="url"
            inputMode="url"
            autoComplete="url"
            maxLength={300}
            placeholder="https://your-site.com"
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
            {saved && !dirty && (
              <>
                <CircleCheck size={16} aria-hidden /> Changes saved.
              </>
            )}
          </p>
          {dirty && (
            <button
              type="button"
              onClick={reset}
              disabled={pending}
              className="rounded-md border border-gray-300 px-4 py-2 text-sm hover:bg-gray-100 disabled:opacity-60"
            >
              Discard
            </button>
          )}
          <button
            type="submit"
            disabled={!dirty || pending}
            className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {pending ? "Saving…" : "Save changes"}
          </button>
        </div>
      </form>
    </SectionCard>
  );
}
