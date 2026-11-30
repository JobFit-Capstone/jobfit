import {
  AtSign,
  Briefcase,
  CheckCircle2,
  ChevronRight,
  Loader2,
  MessageCircleQuestionMark,
  Send,
  Sparkles,
  Square,
  Undo2,
  X,
  XCircle,
} from "lucide-react";

import {
  useLayoutEffect,
  useRef,
  useState,
  type ChangeEvent,
  type KeyboardEvent,
} from "react";

import { Link } from "react-router-dom";

import {
  CLEANUP_PROMPT,
  jobLabel,
  type ChatMessage,
  type EditSummary,
} from "../../hooks/useResumeEditor";

import type { JobOut } from "../../types/api";
import type { AgentQuestion } from "../../types/editor";
import AutoGrowTextarea from "./AutoGrowTextarea";

const SUGGESTIONS = [
  { label: "General cleanup", text: CLEANUP_PROMPT },
  {
    label: "Fit on one page",
    text: "Tighten my resume so it fits on one page without losing the strongest points.",
  },
  {
    label: "Review it",
    text: "What are the weakest parts of my resume, and how would you fix them? Don't edit yet.",
  },
];
const MENTION = /(^|\s)@([^\s@]*)$/;
const MAX_MENTION_OPTIONS = 6;
const TAILOR_TO_TARGET = {
  label: "Tailor to this job",
  text: "Tailor my resume to the selected job posting(s). Prioritize and clarify existing experience that supports the responsibilities and qualifications, using the posting's terminology where accurate. Preserve relevant technical details, accomplishments, and evidence of ownership when tightening bullets. Fix grammar and formatting. Keep every fact true; don't invent skills, experience, or metrics. Identify gaps that need my input.",
};
const TAILOR_TO_SAVED = { label: "Tailor to a saved job", text: "Tailor my resume for @" };

interface Props {
  initialPrompt?: string;
  messages: ChatMessage[];
  aiEnabled: boolean;
  streaming: boolean;
  saving: boolean;
  savedJobs: JobOut[] | null;
  targetJobs: JobOut[];
  maxTargetJobs: number;
  undoableTurnId: string | null;
  // The latest AI turn's questions, while the user can still answer them.
  pendingQuestionsId: string | null;
  onSend: (text: string) => void;
  onAnswer: (turnId: string, answers: string[]) => void;
  onStop: () => void;
  onAddJob: (job: JobOut) => void;
  onRemoveJob: (jobId: string) => void;
  onUndo: (turnId: string) => void;
  onFocusBlock: (blockId: string) => void;
}

function Message({
  message,
  undoable,
  answerable,
  onUndo,
  onAnswer,
  onFocusBlock,
}: {
  message: ChatMessage;
  undoable: boolean;
  answerable: boolean;
  onUndo: () => void;
  onAnswer: (answers: string[]) => void;
  onFocusBlock: (blockId: string) => void;
}) {
  if (message.role === "notice") {
    const Icon = message.tone === "error" ? XCircle : CheckCircle2;
    return (
      <div
        role={message.tone === "error" ? "alert" : "status"}
        className={`flex items-start gap-2 rounded-xl px-3 py-2 text-sm ${message.tone === "error" ? "bg-red-50 text-red-800" : "bg-mint text-mint-ink"}`}
      >
        <Icon size={16} className="mt-0.5 shrink-0" aria-hidden />
        <p>
          {message.content}
          {message.link && (
            <>
              {" "}
              <Link to={message.link.to} className="font-medium underline">
                {message.link.label}
              </Link>
            </>
          )}
        </p>
      </div>
    );
  }

  if (message.role === "user") {
    return (
      <div className="ml-8 space-y-1">
        <p className="whitespace-pre-wrap rounded-[18px] rounded-br-sm bg-navy px-3.5 py-2.5 text-sm text-white">
          {message.content}
        </p>
        {message.jobs && message.jobs.length > 0 && (
          <p className="text-right text-xs text-gray-500">
            Tailoring for {message.jobs.map((job) => job.label).join(", ")}
          </p>
        )}
      </div>
    );
  }

  const edits = message.edits ?? [];
  // A turn that only asks questions has nothing else to show in a bubble.
  const showBubble = Boolean(message.content || message.error || message.status !== "done" || !message.questions?.length);
  return (
    <div className="mr-4 space-y-2">
      {showBubble && (
        <div className="rounded-[18px] rounded-bl-sm border border-line bg-white px-3.5 py-2.5 text-sm">
          {message.content ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            message.status === "streaming" &&
            edits.length === 0 && (
              <p className="text-gray-500">Reading your resume…</p>
            )
          )}
          {message.status === "streaming" && (
            <p
              role="status"
              className="mt-1 flex items-center gap-1.5 text-xs text-gray-500"
            >
              <Loader2 size={12} className="animate-spin" aria-hidden />
              {edits.length > 0
                ? `Editing… ${edits.length} change${edits.length === 1 ? "" : "s"} so far`
                : "Working…"}
            </p>
          )}
          {message.status === "stopped" && (
            <p className="mt-1 text-xs text-gray-500">
              Stopped. Changes made so far were kept.
            </p>
          )}
          {message.error && (
            <p role="alert" className="mt-1 text-xs text-red-700">
              {message.error}
            </p>
          )}
        </div>
      )}
      {edits.length > 0 && (
        <EditList
          message={message}
          edits={edits}
          undoable={undoable}
          onUndo={onUndo}
          onFocusBlock={onFocusBlock}
        />
      )}
      {!!message.questions?.length && (
        <QuestionCard
          questions={message.questions}
          answers={message.answers}
          answerable={answerable}
          onAnswer={onAnswer}
        />
      )}
    </div>
  );
}

function QuestionCard({
  questions,
  answers,
  answerable,
  onAnswer,
}: {
  questions: AgentQuestion[];
  answers?: string[];
  answerable: boolean;
  onAnswer: (answers: string[]) => void;
}) {
  const [draft, setDraft] = useState(() => questions.map(() => ""));
  const sent = answers !== undefined;
  const hasAnswer = draft.some((answer) => answer.trim());

  function setAnswer(index: number, value: string) {
    setDraft((current) => current.map((answer, i) => (i === index ? value : answer)));
  }

  return (
    <form
      aria-label="Questions from the AI editor"
      onSubmit={(event) => {
        event.preventDefault();
        if (answerable && hasAnswer) onAnswer(draft);
      }}
      className="space-y-3 rounded-2xl border border-orange-soft bg-peach/60 px-3.5 py-3 text-sm"
    >
      <p className="flex items-center gap-1.5 text-xs font-bold text-peach-ink">
        <MessageCircleQuestionMark size={14} aria-hidden />
        {sent ? "Your answers" : answerable ? "A few details would help" : "Questions you didn't answer"}
      </p>
      {questions.map((item, index) => (
        <fieldset key={index} disabled={!answerable} className="min-w-0 space-y-1.5">
          <legend className="max-w-full whitespace-normal break-words font-medium text-gray-900">{item.question}</legend>
          {sent ? (
            <p className="whitespace-pre-wrap break-words text-gray-700">{answers[index]?.trim() || "Skipped"}</p>
          ) : (
            <>
              {item.options.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {item.options.map((option) => {
                    const chosen = draft[index] === option;
                    return (
                      <button
                        key={option}
                        type="button"
                        aria-pressed={chosen}
                        onClick={() => setAnswer(index, chosen ? "" : option)}
                        className={`max-w-full rounded-2xl border px-2.5 py-1 text-left text-xs break-words disabled:opacity-60 ${chosen ? "border-indigo-600 bg-indigo-600 text-white" : "border-indigo-200 bg-white text-indigo-900 enabled:hover:bg-indigo-100"}`}
                      >
                        {option}
                      </button>
                    );
                  })}
                </div>
              )}
              {answerable && (
                <AutoGrowTextarea
                  value={draft[index]}
                  onChange={(event) => setAnswer(index, event.target.value)}
                  onKeyDown={(event) => {
                    // Enter sends, as in the main chat; Shift+Enter starts a new line.
                    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                      event.preventDefault();
                      event.currentTarget.form?.requestSubmit();
                    }
                  }}
                  aria-label={`Answer to: ${item.question}`}
                  placeholder={item.options.length ? "Or type your own answer" : "Type your answer"}
                  maxLength={500}
                  maxHeight={120}
                  className="w-full rounded-xl border-[1.5px] border-line bg-white px-2.5 py-1.5 text-sm leading-snug outline-none focus:border-navy"
                />
              )}
            </>
          )}
        </fieldset>
      ))}
      {answerable && (
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs text-gray-600">Leave any blank to skip it.</p>
          <button
            type="submit"
            disabled={!hasAnswer}
            className="inline-flex items-center gap-1.5 rounded-full bg-navy px-3.5 py-1.5 text-xs font-bold text-white hover:bg-navy-deep disabled:opacity-50"
          >
            <Send size={12} aria-hidden /> Send answers
          </button>
        </div>
      )}
    </form>
  );
}

function EditList({
  message,
  edits,
  undoable,
  onUndo,
  onFocusBlock,
}: {
  message: ChatMessage;
  edits: EditSummary[];
  undoable: boolean;
  onUndo: () => void;
  onFocusBlock: (blockId: string) => void;
}) {
  const [expanded, setExpanded] = useState(true);
  return (
    <div className="rounded-xl border border-line bg-white px-3 py-2 text-xs">
      <div className="flex items-center justify-between gap-2">
        <button
          type="button"
          aria-expanded={expanded}
          onClick={() => setExpanded(!expanded)}
          className="inline-flex items-center gap-1 font-medium text-gray-700 hover:text-gray-900"
        >
          <ChevronRight
            size={12}
            className={expanded ? "rotate-90" : ""}
            aria-hidden
          />
          {edits.length} change{edits.length === 1 ? "" : "s"}
          {message.undone ? " (undone)" : ""}
        </button>
        {undoable && !message.undone && (
          <button
            type="button"
            onClick={onUndo}
            className="inline-flex items-center gap-1 rounded-full border-[1.5px] border-line-strong px-2.5 py-0.5 font-bold hover:bg-gray-50"
          >
            <Undo2 size={12} aria-hidden /> Undo
          </button>
        )}
      </div>
      {expanded && (
        <ul className="mt-2 flex flex-wrap gap-1.5">
          {edits.map((edit) => (
            <li key={edit.id}>
              <button
                type="button"
                disabled={message.undone || edit.action === "delete"}
                onClick={() => onFocusBlock(edit.blockId)}
                title={
                  edit.action === "delete" || message.undone
                    ? undefined
                    : "Show in the preview"
                }
                className="rounded-full bg-gray-100 px-2 py-0.5 text-left text-gray-700 hover:bg-gray-200 disabled:cursor-default disabled:hover:bg-gray-100"
              >
                {edit.action === "delete"
                  ? "Removed: "
                  : edit.action === "insert"
                    ? "Added: "
                    : edit.action === "move"
                      ? "Moved: "
                      : ""}
                {edit.reason || "Edit"}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function EditorChat(props: Props) {
  const {
    messages,
    aiEnabled,
    streaming,
    saving,
    savedJobs,
    targetJobs,
    maxTargetJobs,
  } = props;
  const [text, setText] = useState(
    aiEnabled
      ? props.initialPrompt || (targetJobs.length > 0
        ? TAILOR_TO_TARGET.text
        : CLEANUP_PROMPT)
      : "",
  );
  const [mention, setMention] = useState<{
    query: string;
    start: number;
  } | null>(null);
  const [activeOption, setActiveOption] = useState(0);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const pinnedToBottom = useRef(true);

  const options = mention
    ? (savedJobs ?? [])
        .filter((job) => !targetJobs.some((target) => target.id === job.id))
        .filter((job) =>
          jobLabel(job).toLowerCase().includes(mention.query.toLowerCase()),
        )
        .slice(0, MAX_MENTION_OPTIONS)
    : [];
  const busy = streaming || saving;

  // Keep the newest message in view unless the user scrolled up to read.
  useLayoutEffect(() => {
    const list = listRef.current;
    if (list && pinnedToBottom.current) list.scrollTop = list.scrollHeight;
  }, [messages]);

  // Grow the input with its content. Measure again when its width changes,
  // including when a collapsed sidebar opens: a hidden input measures as zero.
  useLayoutEffect(() => {
    const input = inputRef.current;
    if (!input) return;
    const fit = () => {
      if (input.offsetWidth === 0) return;
      input.style.height = "auto";
      input.style.height = `${Math.min(input.scrollHeight, 200)}px`;
    };
    fit();
    let width = input.offsetWidth;
    const observer = new ResizeObserver(() => {
      if (input.offsetWidth === width) return;
      width = input.offsetWidth;
      fit();
    });
    observer.observe(input);
    return () => observer.disconnect();
  }, [text]);

  function updateMention(value: string, caret: number) {
    const match = MENTION.exec(value.slice(0, caret));
    const next = match
      ? { query: match[2], start: caret - match[2].length - 1 }
      : null;
    if (next?.query !== mention?.query) setActiveOption(0);
    setMention(next);
  }

  function handleChange(event: ChangeEvent<HTMLTextAreaElement>) {
    setText(event.target.value);
    updateMention(event.target.value, event.target.selectionStart);
  }

  function pick(job: JobOut) {
    if (!mention) return;
    const before = text.slice(0, mention.start);
    const after = text.slice(mention.start + 1 + mention.query.length);
    const inserted = `@${job.title} `;
    const next = `${before}${inserted}${after.replace(/^\s+/, "")}`;
    setText(next);
    setMention(null);
    props.onAddJob(job);
    requestAnimationFrame(() => {
      const caret = before.length + inserted.length;
      inputRef.current?.focus();
      inputRef.current?.setSelectionRange(caret, caret);
    });
  }

  function submit() {
    if (!text.trim() || busy) return;
    props.onSend(text);
    setText("");
    setMention(null);
    pinnedToBottom.current = true;
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (mention) {
      if (event.key === "Escape") {
        event.preventDefault();
        setMention(null);
        return;
      }
      if (options.length > 0) {
        if (event.key === "ArrowDown" || event.key === "ArrowUp") {
          event.preventDefault();
          const step = event.key === "ArrowDown" ? 1 : -1;
          setActiveOption(
            (index) => (index + step + options.length) % options.length,
          );
          return;
        }
        if (event.key === "Enter" || event.key === "Tab") {
          event.preventDefault();
          pick(options[activeOption]);
          return;
        }
      }
    }
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      submit();
    }
  }

  function applySuggestion(value: string) {
    setText(value);
    requestAnimationFrame(() => {
      const input = inputRef.current;
      if (!input) return;
      input.focus();
      input.setSelectionRange(value.length, value.length);
      updateMention(value, value.length);
    });
  }

  const showSuggestions =
    aiEnabled && !busy && !messages.some((message) => message.role === "user");

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div
        ref={listRef}
        className="min-h-0 flex-1 space-y-3 overflow-y-auto p-4"
        onScroll={(event) => {
          const list = event.currentTarget;
          pinnedToBottom.current =
            list.scrollHeight - list.scrollTop - list.clientHeight < 40;
        }}
      >
        {messages.map((message) => (
          <Message
            key={message.id}
            message={message}
            undoable={message.id === props.undoableTurnId}
            answerable={message.id === props.pendingQuestionsId && !busy}
            onUndo={() => props.onUndo(message.id)}
            onAnswer={(answers) => props.onAnswer(message.id, answers)}
            onFocusBlock={props.onFocusBlock}
          />
        ))}
        {saving && (
          <p
            role="status"
            className="flex items-center gap-1.5 text-xs text-gray-500"
          >
            <Loader2 size={12} className="animate-spin" aria-hidden /> Saving to
            your documents…
          </p>
        )}
      </div>

      <div className="border-t border-line bg-white p-3">
        {showSuggestions && (
          <div className="mb-2 flex flex-wrap gap-1.5">
            {[targetJobs.length === 1 ? TAILOR_TO_TARGET : TAILOR_TO_SAVED, ...SUGGESTIONS].map((suggestion) => (
              <button
                key={suggestion.label}
                type="button"
                onClick={() => applySuggestion(suggestion.text)}
                className="inline-flex items-center gap-1 rounded-full border border-gray-200 px-2.5 py-1 text-xs text-gray-700 hover:bg-gray-100"
              >
                <Sparkles size={12} aria-hidden /> {suggestion.label}
              </button>
            ))}
          </div>
        )}

        {targetJobs.length > 0 && (
          <div className="mb-2 flex flex-wrap items-center gap-1.5 text-xs">
            <span className="text-gray-500">Tailoring for</span>
            {targetJobs.map((job) => (
              <span
                key={job.id}
                className="inline-flex items-center gap-1 rounded-full bg-mist py-0.5 pl-2.5 pr-1 font-bold text-mist-ink"
              >
                <Briefcase size={12} aria-hidden /> {jobLabel(job)}
                <button
                  type="button"
                  aria-label={`Stop tailoring for ${jobLabel(job)}`}
                  disabled={busy}
                  onClick={() => props.onRemoveJob(job.id)}
                  className="rounded-full p-0.5 hover:bg-indigo-100"
                >
                  <X size={12} aria-hidden />
                </button>
              </span>
            ))}
          </div>
        )}

        <div className="relative">
          {mention && (
            <div className="absolute bottom-full left-0 z-10 mb-2 w-full overflow-hidden rounded-2xl border border-line bg-white shadow-[0_16px_40px_rgba(0,36,78,0.14)]">
              <p className="border-b border-gray-100 px-3 py-1.5 text-xs font-medium text-gray-500">
                Saved jobs
              </p>
              {savedJobs === null ? (
                <p className="px-3 py-2 text-sm text-gray-500">
                  Loading saved jobs…
                </p>
              ) : targetJobs.length >= maxTargetJobs ? (
                <p className="px-3 py-2 text-sm text-gray-500">
                  You can tailor for up to {maxTargetJobs} jobs at once.
                </p>
              ) : options.length === 0 ? (
                <p className="px-3 py-2 text-sm text-gray-500">
                  {savedJobs.length === 0 ? (
                    <>
                      No saved jobs yet.{" "}
                      <Link to="/jobs" className="underline">
                        Find jobs to save
                      </Link>
                      .
                    </>
                  ) : (
                    "No saved jobs match."
                  )}
                </p>
              ) : (
                <ul role="listbox" id="mention-options" aria-label="Saved jobs">
                  {options.map((job, index) => (
                    <li
                      key={job.id}
                      id={`mention-${job.id}`}
                      role="option"
                      aria-selected={index === activeOption}
                      onPointerDown={(event) => {
                        event.preventDefault();
                        pick(job);
                      }}
                      onPointerEnter={() => setActiveOption(index)}
                      className={`cursor-pointer px-3 py-2 text-sm ${index === activeOption ? "bg-gray-100" : ""}`}
                    >
                      <span className="font-medium">{job.title}</span>
                      {job.company_name && (
                        <span className="text-gray-500">
                          {" "}
                          · {job.company_name}
                        </span>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
          <label htmlFor="editor-message" className="sr-only">
            Message the AI editor
          </label>
          <div className="flex items-end gap-2 rounded-2xl border-[1.5px] border-line bg-white p-2 focus-within:border-navy focus-within:ring-2 focus-within:ring-navy/15">
            <textarea
              id="editor-message"
              ref={inputRef}
              rows={2}
              value={text}
              onChange={handleChange}
              onKeyDown={handleKeyDown}
              onClick={(event) =>
                updateMention(
                  event.currentTarget.value,
                  event.currentTarget.selectionStart,
                )
              }
              onBlur={() => setMention(null)}
              placeholder={
                aiEnabled
                  ? "Ask for changes, or type @ to tailor to a saved job"
                  : 'Type "save resume" to save'
              }
              role="combobox"
              aria-expanded={mention !== null && options.length > 0}
              aria-controls="mention-options"
              aria-activedescendant={
                mention && options[activeOption]
                  ? `mention-${options[activeOption].id}`
                  : undefined
              }
              className="max-h-[200px] min-h-[2.5rem] flex-1 resize-none bg-transparent text-sm outline-none"
            />
            {streaming ? (
              <button
                type="button"
                onClick={props.onStop}
                aria-label="Stop"
                className="rounded-full bg-navy p-2.5 text-white hover:bg-navy-deep"
              >
                <Square size={16} aria-hidden />
              </button>
            ) : (
              <button
                type="button"
                onClick={submit}
                disabled={!text.trim() || saving}
                aria-label="Send"
                className="rounded-full bg-navy p-2.5 text-white hover:bg-navy-deep disabled:opacity-40"
              >
                <Send size={16} aria-hidden />
              </button>
            )}
          </div>
          <p className="mt-1.5 flex items-center gap-1 text-[11px] text-gray-500">
            <AtSign size={11} aria-hidden /> to tag a saved job · “save resume”
            saves to your documents · Shift+Enter for a new line
          </p>
        </div>
      </div>
    </div>
  );
}
