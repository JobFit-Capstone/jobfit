import { ChevronRight, History } from "lucide-react";
import { Link } from "react-router-dom";
import { useApi } from "../../hooks/useApi";
import { getAnalysisHistory } from "../../services/api";
import { scoreBand } from "../scoreBand";
import SectionCard from "../SectionCard";
import { SectionRowsSkeleton } from "../Skeleton";
import { ErrorMessage } from "../StatusMessage";

const RECENT_COUNT = 5;
const getRecentAnalyses = () => getAnalysisHistory(RECENT_COUNT);

export default function ProfileAnalyses() {
  const { data, error, retry, loading } = useApi(getRecentAnalyses);

  return (
    <SectionCard
      id="recent-analyses"
      icon={History}
      title="Recent analyses"
      description={`Your last ${RECENT_COUNT} job analyses.`}
      action={
        <Link
          to="/analyze"
          className="inline-flex items-center rounded-md border border-gray-300 px-3 py-1.5 text-sm hover:bg-gray-100"
        >
          Analyze a job
        </Link>
      }
    >
      {loading && <SectionRowsSkeleton label="Loading analyses…" variant="score" />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {data?.length === 0 && (
        <p className="text-sm text-gray-600">
          No analyses yet.{" "}
          <Link to="/analyze" className="underline">
            Analyze a job
          </Link>{" "}
          to see how your resume matches.
        </p>
      )}
      {data && data.length > 0 && (
        <>
          <ul className="divide-y divide-gray-100">
            {data.map((analysis) => {
              const score = Math.max(
                0,
                Math.min(100, Math.round(analysis.overall_score)),
              );
              return (
                <li key={analysis.id}>
                  <Link
                    to={`/analyses/${analysis.id}`}
                    className="-mx-2 flex items-center gap-3 rounded-md px-2 py-2.5 hover:bg-gray-50"
                  >
                    <span
                      className={`flex size-10 shrink-0 items-center justify-center rounded-full text-sm font-semibold ${scoreBand(score).badge}`}
                      aria-label={`Score ${score} out of 100`}
                    >
                      {score}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p
                        className="truncate text-sm font-medium"
                        title={analysis.title}
                      >
                        {analysis.title}
                      </p>
                      <p className="truncate text-xs text-gray-500">
                        {analysis.filename || "Resume"} ·{" "}
                        {new Date(analysis.created_at).toLocaleDateString(
                          undefined,
                          { dateStyle: "medium" },
                        )}
                      </p>
                    </div>
                    <ChevronRight
                      size={16}
                      className="shrink-0 text-gray-400"
                      aria-hidden
                    />
                  </Link>
                </li>
              );
            })}
          </ul>
          <Link
            to="/history"
            className="mt-3 inline-block text-sm font-medium underline"
          >
            View full history
          </Link>
        </>
      )}
    </SectionCard>
  );
}
