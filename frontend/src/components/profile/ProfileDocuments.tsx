import { FileText, Upload } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { useApi } from "../../hooks/useApi";
import { activeResume, getResumes, setActiveResume } from "../../services/api";
import { errorMessage } from "../../utils/validation";
import { SectionRowsSkeleton } from "../Skeleton";
import { ErrorMessage } from "../StatusMessage";
import SectionCard from "../SectionCard";

const PREVIEW_COUNT = 5;

export default function ProfileDocuments() {
  const { data, setData, error, retry, loading } = useApi(getResumes);
  const [showAll, setShowAll] = useState(false);
  const [saving, setSaving] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const items = data?.items ?? [];
  const activeId = data ? activeResume(data)?.resume_id : undefined;
  // The active resume stays visible even when it is older than the preview.
  const visible = showAll
    ? items
    : items.filter((resume, index) => index < PREVIEW_COUNT || resume.resume_id === activeId);
  const hidden = items.length - visible.length;

  async function choose(resumeId: string) {
    // Ignored rather than disabled, so the focused radio keeps focus.
    if (saving || resumeId === activeId) return;
    const previous = data?.active_resume_id ?? null;
    setSaving(true);
    setFailure(null);
    setData((current) => current && { ...current, active_resume_id: resumeId });
    try {
      await setActiveResume(resumeId);
    } catch (reason) {
      setData((current) => current && { ...current, active_resume_id: previous });
      setFailure(errorMessage(reason, "Could not change your active resume. Please try again."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <SectionCard
      id="documents"
      icon={FileText}
      title="Documents"
      description={items.length > 0
        ? "Your active resume is matched against jobs and preselected when you analyze one."
        : undefined}
      action={
        <Link
          to="/upload"
          className="inline-flex items-center gap-1.5 rounded-md border border-gray-300 px-3 py-1.5 text-sm hover:bg-gray-100"
        >
          <Upload size={14} aria-hidden /> Upload
        </Link>
      }
    >
      {loading && <SectionRowsSkeleton label="Loading documents…" variant="choice" />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {data && items.length === 0 && (
        <p className="text-sm text-gray-600">
          No resumes uploaded yet.{" "}
          <Link to="/upload" className="underline">
            Upload your first resume
          </Link>
        </p>
      )}
      {items.length > 0 && (
        <>
          <fieldset aria-busy={saving}>
            <legend className="sr-only">Active resume</legend>
            <ul className="space-y-1.5">
              {visible.map((resume) => {
                const active = resume.resume_id === activeId;
                return (
                  <li key={resume.resume_id}>
                    <label
                      className={`flex cursor-pointer items-center gap-3 rounded-lg border px-3 py-2.5 transition-colors has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-gray-900 ${
                        active ? "border-gray-900 bg-gray-50" : "border-gray-200 hover:bg-gray-50"
                      }`}
                    >
                      <input
                        type="radio"
                        name="active-resume"
                        value={resume.resume_id}
                        checked={active}
                        onChange={() => void choose(resume.resume_id)}
                        className="size-4 shrink-0 accent-gray-900"
                      />
                      <span className="min-w-0 flex-1">
                        <span
                          className="block truncate text-sm font-medium"
                          title={resume.filename ?? undefined}
                        >
                          {resume.filename || "Resume"}
                        </span>
                        <span className="block text-xs text-gray-500">
                          Uploaded{" "}
                          {new Date(resume.created_at).toLocaleDateString(undefined, {
                            dateStyle: "medium",
                          })}
                        </span>
                      </span>
                      {active && (
                        <span className="shrink-0 rounded-full bg-gray-900 px-2 py-0.5 text-xs font-medium text-white">
                          Active
                        </span>
                      )}
                    </label>
                  </li>
                );
              })}
            </ul>
          </fieldset>
          {saving && <p role="status" className="mt-2 text-sm text-gray-600">Saving…</p>}
          {failure && <div className="mt-3"><ErrorMessage message={failure} /></div>}
          <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-sm font-medium">
            {hidden > 0 && (
              <button type="button" onClick={() => setShowAll(true)} className="underline">
                Show {hidden} more
              </button>
            )}
            <Link to="/documents" className="underline">
              Manage documents
            </Link>
          </div>
        </>
      )}
    </SectionCard>
  );
}
