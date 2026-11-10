import { FileText, Upload } from "lucide-react";
import { Link } from "react-router-dom";
import { useApi } from "../../hooks/useApi";
import { getResumes } from "../../services/api";
import { ErrorMessage, LoadingMessage } from "../StatusMessage";
import SectionCard from "../SectionCard";

const PREVIEW_COUNT = 5;

export default function ProfileDocuments() {
  const { data, error, retry, loading } = useApi(getResumes);
  const items = data?.items ?? [];

  return (
    <SectionCard
      id="documents"
      icon={FileText}
      title="Documents"
      action={
        <Link
          to="/upload"
          className="inline-flex items-center gap-1.5 rounded-md border border-gray-300 px-3 py-1.5 text-sm hover:bg-gray-100"
        >
          <Upload size={14} aria-hidden /> Upload
        </Link>
      }
    >
      {loading && <LoadingMessage label="Loading documents…" />}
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
          <ul className="divide-y divide-gray-100">
            {items.slice(0, PREVIEW_COUNT).map((resume) => (
              <li
                key={resume.resume_id}
                className="flex items-center gap-3 py-2.5"
              >
                <FileText
                  size={18}
                  className="shrink-0 text-gray-400"
                  aria-hidden
                />
                <div className="min-w-0">
                  <p
                    className="truncate text-sm font-medium"
                    title={resume.filename ?? undefined}
                  >
                    {resume.filename || "Resume"}
                  </p>
                  <p className="text-xs text-gray-500">
                    Uploaded{" "}
                    {new Date(resume.created_at).toLocaleDateString(undefined, {
                      dateStyle: "medium",
                    })}
                  </p>
                </div>
              </li>
            ))}
          </ul>
          <Link
            to="/documents"
            className="mt-3 inline-block text-sm font-medium underline"
          >
            {items.length > PREVIEW_COUNT
              ? `Manage all ${items.length} documents`
              : "Manage documents"}
          </Link>
        </>
      )}
    </SectionCard>
  );
}
