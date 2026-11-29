import { Bookmark, BookmarkX, LoaderCircle } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { useSavedJobs } from "../../context/useSavedJobs";
import type { JobOut } from "../../types/api";
import { SectionRowsSkeleton } from "../Skeleton";
import { ErrorMessage } from "../StatusMessage";
import SectionCard from "../SectionCard";

const PREVIEW_COUNT = 5;

export default function ProfileSavedJobs() {
  const { jobs, loading, error, retry, pending, toggle } = useSavedJobs();
  const [failure, setFailure] = useState<string | null>(null);

  async function unsave(job: JobOut) {
    setFailure(null);
    try {
      await toggle(job);
    } catch {
      setFailure(`Could not remove ${job.title}. Try again.`);
    }
  }

  return (
    <SectionCard id="saved-jobs" icon={Bookmark} title="Saved jobs">
      {loading && <SectionRowsSkeleton label="Loading saved jobs…" />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {failure && (
        <p role="alert" className="mb-2 text-sm text-red-700">
          {failure}
        </p>
      )}
      {jobs?.length === 0 && (
        <p className="text-sm text-gray-600">
          No saved jobs yet.{" "}
          <Link to="/jobs" className="underline">
            Browse jobs
          </Link>
        </p>
      )}
      {jobs && jobs.length > 0 && (
        <>
          <ul className="divide-y divide-gray-100">
            {jobs.slice(0, PREVIEW_COUNT).map((job) => {
              const remote =
                job.is_remote &&
                !/remote/i.test(job.location ?? "") &&
                "Remote";
              const meta = [job.company_name, job.location, remote]
                .filter(Boolean)
                .join(" · ");
              const busy = pending.has(job.id);
              return (
                <li key={job.id} className="flex items-start gap-3 py-2.5">
                  <div className="min-w-0 flex-1">
                    <Link
                      to={`/jobs/${job.id}`}
                      className="block truncate text-sm font-medium hover:underline"
                      title={job.title}
                    >
                      {job.title}
                    </Link>
                    {meta && (
                      <p className="truncate text-xs text-gray-500">{meta}</p>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() => void unsave(job)}
                    disabled={busy}
                    aria-label={`Remove ${job.title} from saved jobs`}
                    title="Remove from saved"
                    className="shrink-0 rounded-md p-1.5 text-gray-500 hover:bg-gray-100 hover:text-red-700 disabled:opacity-60"
                  >
                    {busy ? (
                      <LoaderCircle
                        size={16}
                        className="animate-spin"
                        aria-hidden
                      />
                    ) : (
                      <BookmarkX size={16} aria-hidden />
                    )}
                  </button>
                </li>
              );
            })}
          </ul>
          <Link
            to="/saved"
            className="mt-3 inline-block text-sm font-medium underline"
          >
            {jobs.length > PREVIEW_COUNT
              ? `View all ${jobs.length} saved jobs`
              : "View saved jobs"}
          </Link>
        </>
      )}
    </SectionCard>
  );
}
