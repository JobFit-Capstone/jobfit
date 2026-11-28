import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type MouseEvent,
  type ReactNode,
} from "react";
import type { ResumeBlock } from "../../types/editor";
import {
  dismissRemoved,
  editBlock,
  highlightOf,
  markReviewed,
  moveBack,
  removeBlock,
  restoreRemoved,
  restoreVersion,
  type HighlightKind,
  type RemovedBlock,
  type TrackedDocument,
} from "../../utils/resumeDocument";
import ChangePopover, { type PopoverTarget } from "./ChangePopover";

// US Letter at 96 px per inch, with the PDF's 0.5 in margins. These styles
// mirror RESUME_CSS in backend/libraries/resumes/document_render.py.
const PAGE_WIDTH = 816;
const PAGE_HEIGHT = 1056;
const MARGIN = 48;
const CONTENT_HEIGHT = PAGE_HEIGHT - 2 * MARGIN;
const POPOVER_WIDTH = 340;

const BLOCK_CLASSES: Record<ResumeBlock["kind"], string> = {
  name: "mb-[2pt] text-center text-[20pt] font-bold",
  contact: "text-center text-[9.5pt] text-[#333]",
  section:
    "mt-[10pt] mb-[4pt] border-b-[0.75pt] border-[#111] pb-[1pt] text-[11pt] font-bold uppercase",
  entry: "mt-[6pt] flex justify-between gap-[8pt] font-bold",
  subentry: "flex justify-between gap-[8pt] text-[10pt] italic",
  bullet: "mt-[1pt] ml-[14pt] indent-[-9pt]",
  text: "mt-[2pt]",
};

const LABEL_LINE = /^[^:]{1,40}:\s/;

const HIGHLIGHTS: Record<HighlightKind, string> = {
  added: "bg-emerald-50 outline-emerald-400",
  edited: "bg-amber-50 outline-amber-400",
  moved: "bg-sky-50 outline-sky-400",
};

export function BlockContent({ block }: { block: ResumeBlock }) {
  const className = BLOCK_CLASSES[block.kind];
  switch (block.kind) {
    case "entry":
    case "subentry":
      return (
        <div className={className}>
          <span>{block.text}</span>
          {block.meta && (
            <span className="font-normal whitespace-nowrap">
              {block.meta}
            </span>
          )}
        </div>
      );
    case "bullet":
      return (
        <p className={className}>
          {"• "}
          {block.text}
        </p>
      );
    case "text":
      if (LABEL_LINE.test(block.text)) {
        const [label, ...rest] = block.text.split(":");
        return (
          <p className={className}>
            <b>{label}:</b>
            {rest.join(":")}
          </p>
        );
      }
      return <p className={className}>{block.text}</p>;
    default:
      return <div className={className}>{block.text}</div>;
  }
}

interface Props {
  tracked: TrackedDocument;
  onChange: (update: (current: TrackedDocument) => TrackedDocument) => void;
  showChanges: boolean;
  readOnly: boolean;
  // The latest AI edit, to flash and scroll into view while the AI works.
  lastEdit: { blockId: string; at: number } | null;
  follow: boolean;
  // A block picked from the chat, to scroll to and show the versions of.
  focus: { blockId: string; at: number } | null;
}

export default function ResumePreview({
  tracked,
  onChange,
  showChanges,
  readOnly,
  lastEdit,
  follow,
  focus,
}: Props) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const pageRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(1);
  const [pageCount, setPageCount] = useState(1);
  const [popover, setPopover] = useState<{
    target: PopoverTarget;
    position: { top: number; left: number; width: number };
  } | null>(null);

  // Fit the page to the pane's width.
  useLayoutEffect(() => {
    const scroller = scrollRef.current;
    if (!scroller) return;
    const observer = new ResizeObserver(() =>
      setScale(Math.min(1, (scroller.clientWidth - 32) / PAGE_WIDTH)),
    );
    observer.observe(scroller);
    return () => observer.disconnect();
  }, []);

  // Approximate page breaks from the content height.
  useLayoutEffect(() => {
    const page = pageRef.current;
    if (!page) return;
    const observer = new ResizeObserver(() => {
      setPageCount(
        Math.max(
          1,
          Math.ceil((page.scrollHeight - 2 * MARGIN) / CONTENT_HEIGHT),
        ),
      );
    });
    observer.observe(page);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!lastEdit || !follow) return;
    scrollRef.current
      ?.querySelector(`[data-block-id="${CSS.escape(lastEdit.blockId)}"]`)
      ?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [lastEdit, follow]);

  const close = useCallback(() => setPopover(null), []);

  const open = useCallback((target: PopoverTarget, element: HTMLElement) => {
    const scroller = scrollRef.current;
    if (!scroller) return;
    const host = scroller.getBoundingClientRect();
    const rect = element.getBoundingClientRect();
    const width = Math.min(POPOVER_WIDTH, host.width - 16);
    setPopover({
      target,
      position: {
        top: rect.bottom - host.top + scroller.scrollTop + 6,
        left: Math.max(
          8,
          Math.min(
            rect.left - host.left + scroller.scrollLeft,
            host.width - width - 8,
          ),
        ),
        width,
      },
    });
  }, []);

  useEffect(() => {
    if (!focus) return;
    const element = scrollRef.current?.querySelector<HTMLElement>(
      `[data-block-id="${CSS.escape(focus.blockId)}"]`,
    );
    if (!element) return;
    element.scrollIntoView({ block: "center" });
    open({ type: "block", id: focus.blockId }, element);
  }, [focus, open]);

  // Hide the popover if its block disappears, e.g. after undoing a turn.
  const target = popover?.target;
  const visiblePopover =
    target !== undefined &&
    (target.type === "block"
      ? tracked.blocks.some((block) => block.id === target.id)
      : tracked.removed.includes(target.removed))
      ? popover
      : null;

  function act(update: (current: TrackedDocument) => TrackedDocument) {
    onChange(update);
    setPopover(null);
  }

  function changeAnchorProps(target: PopoverTarget, label: string) {
    return {
      role: "button",
      tabIndex: 0,
      "aria-label": label,
      "data-change-anchor": true,
      onClick: (event: MouseEvent<HTMLElement>) =>
        open(target, event.currentTarget),
      onKeyDown: (event: KeyboardEvent<HTMLElement>) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          open(target, event.currentTarget);
        }
      },
    };
  }

  const removedAfter = new Map<string | null, RemovedBlock[]>();
  if (showChanges) {
    const present = new Set([
      ...tracked.blocks.map((block) => block.id),
      ...tracked.removed.map((item) => item.block.id),
    ]);
    for (const item of tracked.removed) {
      // Removed blocks whose neighbour is also gone go at the end.
      const key =
        item.afterId === null || present.has(item.afterId)
          ? item.afterId
          : "__end__";
      removedAfter.set(key, [...(removedAfter.get(key) ?? []), item]);
    }
  }

  function renderRemoved(afterId: string | null): ReactNode[] {
    return (removedAfter.get(afterId) ?? []).flatMap((item) => [
      <div
        key={`removed-${item.change.editId}`}
        data-block-id={item.block.id}
        className="my-0.5 cursor-pointer rounded-sm bg-rose-50 text-rose-700 line-through decoration-rose-400 opacity-80 outline-1 outline-offset-2 outline-rose-300 hover:outline"
        {...changeAnchorProps(
          { type: "removed", removed: item },
          `Removed: ${item.block.text}`,
        )}
      >
        <BlockContent block={item.block} />
      </div>,
      ...renderRemoved(item.block.id),
    ]);
  }

  return (
    <div
      ref={scrollRef}
      className="relative h-full overflow-auto bg-gray-100 p-4"
    >
      <div style={{ zoom: scale }} className="mx-auto">
        <div
          ref={pageRef}
          className="relative mx-auto w-[816px] min-h-[1056px] bg-white p-[48px] text-[10.5pt] leading-[1.25] text-[#111] shadow-md ring-1 ring-gray-200 [font-family:Helvetica,Arial,'Nimbus_Sans',sans-serif]"
        >
          {Array.from({ length: pageCount - 1 }, (_, index) => (
            <div
              key={index}
              aria-hidden
              className="pointer-events-none absolute inset-x-0 border-t border-dashed border-gray-300"
              style={{ top: MARGIN + CONTENT_HEIGHT * (index + 1) }}
            >
              <span className="absolute right-2 -top-2.5 bg-white px-1 text-[10px] text-gray-400">
                Page {index + 2}
              </span>
            </div>
          ))}
          {renderRemoved(null)}
          {tracked.blocks.map((block) => {
            const highlight = showChanges
              ? highlightOf(tracked, block.id)
              : null;
            const flashing =
              highlight !== null && lastEdit?.blockId === block.id;
            const selected =
              visiblePopover?.target.type === "block" &&
              visiblePopover.target.id === block.id;
            return [
              <div
                key={flashing ? `${block.id}:${lastEdit.at}` : block.id}
                data-block-id={block.id}
                className={
                  highlight
                    ? `cursor-pointer rounded-sm outline-1 outline-offset-2 ${HIGHLIGHTS[highlight]} ${flashing ? "motion-safe:animate-edit-flash" : ""} ${selected ? "outline-2" : "hover:outline-2"}`
                    : undefined
                }
                {...(highlight
                  ? changeAnchorProps(
                      { type: "block", id: block.id },
                      `${highlight} block: ${block.text}. Edit or show versions`,
                    )
                  : {})}
              >
                <BlockContent block={block} />
              </div>,
              ...renderRemoved(block.id),
            ];
          })}
          {renderRemoved("__end__")}
        </div>
      </div>
      {visiblePopover && (
        <ChangePopover
          target={visiblePopover.target}
          tracked={tracked}
          position={visiblePopover.position}
          readOnly={readOnly}
          onClose={close}
          onRestoreVersion={(version) =>
            act((current) => restoreVersion(current, version))
          }
          onEditBlock={(block) => act((current) => editBlock(current, block))}
          onRemoveAddition={(id) => act((current) => removeBlock(current, id))}
          onMoveBack={(id, fromAfterId) =>
            act((current) => moveBack(current, id, fromAfterId))
          }
          onReviewed={(id) => act((current) => markReviewed(current, id))}
          onRestoreRemoved={(removed) =>
            act((current) => restoreRemoved(current, removed))
          }
          onDismissRemoved={(removed) =>
            act((current) => dismissRemoved(current, removed))
          }
        />
      )}
    </div>
  );
}
