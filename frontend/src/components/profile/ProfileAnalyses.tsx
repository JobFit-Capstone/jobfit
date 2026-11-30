import { ChevronRight, History } from "lucide-react";
import { Link } from "react-router-dom";
import { useApi } from "../../hooks/useApi";
import { getAnalysisHistory } from "../../services/api";
import { scoreBand } from "../scoreBand";
import SectionCard from "../SectionCard";
import { button } from "../ui";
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
      tone="butter"
      description={`Your last ${RECENT_COUNT} job analyses.`}
      action={
        <Link
          to="/analyze"
          className={button.soft}
        >
          Analyze a job
        </Link>
      }
    >
      {loading && <SectionRowsSkeleton label="Loading analyses…" variant="score" />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {data?.length === 0 && (
        <p className="text-sm text-muted">
          No analyses yet.{" "}
          <Link to="/analyze" className="font-bold text-navy underline">
            Analyze a job
          </Link>{" "}
          to see how your resume matches.
        </p>
      )}
      {data && data.length > 0 && (
        <>
          <ul className="divide-y divide-line-soft">
            {data.map((analysis) => {
              const score = Math.max(
                0,
                Math.min(100, Math.round(analysis.overall_score)),
              );
              return (
                <li key={analysis.id}>
                  <Link
                    to={`/analyses/${analysis.id}`}
                    className="-mx-2 flex items-center gap-3 rounded-xl px-2 py-2.5 hover:bg-gray-50"
                  >
                    <span
                      className={`flex size-11 shrink-0 items-center justify-center rounded-full font-display text-[15px] font-extrabold ${scoreBand(score).badge}`}
                      aria-label={`Score ${score} out of 100`}
                    >
                      {score}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p
                        className="truncate text-sm font-bold"
                        title={analysis.title}
                      >
                        {analysis.title}
                      </p>
                      <p className="truncate text-xs text-muted">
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
            className="mt-4 inline-block text-sm font-bold underline"
          >
            View full history
          </Link>
        </>
      )}
    </SectionCard>
  );
}
