import { Check, History, RotateCcw, Undo2, X } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";
import type { ResumeBlock } from "../../types/editor";
import {
  highlightOf,
  sameContent,
  versionsOf,
  type RemovedBlock,
  type TrackedDocument,
} from "../../utils/resumeDocument";

export type PopoverTarget =
  { type: "block"; id: string } | { type: "removed"; removed: RemovedBlock };

interface Props {
  target: PopoverTarget;
  tracked: TrackedDocument;
  position: { top: number; left: number; width: number };
  // While the AI is editing, versions are shown but can't be changed.
  readOnly: boolean;
  onRestoreVersion: (version: ResumeBlock) => void;
  onRemoveAddition: (blockId: string) => void;
  onMoveBack: (blockId: string, fromAfterId: string | null) => void;
  onReviewed: (blockId: string) => void;
  onRestoreRemoved: (removed: RemovedBlock) => void;
  onDismissRemoved: (removed: RemovedBlock) => void;
  onClose: () => void;
}

const TITLES = {
  added: "Added by AI",
  edited: "Edited",
  moved: "Moved",
} as const;

function BlockText({
  block,
  struck = false,
}: {
  block: ResumeBlock;
  struck?: boolean;
}) {
  return (
    <p
      className={`text-sm leading-snug text-gray-800 ${struck ? "line-through decoration-rose-400" : ""}`}
    >
      {block.text}
      {block.meta && (
        <span className="ml-2 whitespace-nowrap text-gray-500">
          {block.meta}
        </span>
      )}
    </p>
  );
}

const buttonClass =
  "inline-flex items-center gap-1 rounded-md border border-gray-300 bg-white px-2 py-1 text-xs font-medium hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-50";

export default function ChangePopover(props: Props) {
  const { target, tracked, position, readOnly, onClose } = props;
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    ref.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    const onPointer = (event: PointerEvent) => {
      const element = event.target as Element | null;
      if (
        ref.current?.contains(element) ||
        element?.closest("[data-change-anchor]")
      )
        return;
      onClose();
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onPointer);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onPointer);
    };
  }, [onClose]);

  let title: string;
  let body: ReactNode;
  let footer: ReactNode = null;

  if (target.type === "removed") {
    const { removed } = target;
    title = "Removed by AI";
    body = (
      <>
        <BlockText block={removed.block} struck />
        {removed.change.reason && (
          <p className="mt-2 text-xs text-gray-500">
            Why: {removed.change.reason}
          </p>
        )}
      </>
    );
    footer = (
      <>
        <button
          type="button"
          disabled={readOnly}
          className={buttonClass}
          onClick={() => props.onRestoreRemoved(removed)}
        >
          <RotateCcw size={12} aria-hidden /> Restore
        </button>
        <button
          type="button"
          disabled={readOnly}
          className={buttonClass}
          onClick={() => props.onDismissRemoved(removed)}
        >
          <Check size={12} aria-hidden /> Keep removed
        </button>
      </>
    );
  } else {
    const block = tracked.blocks.find((item) => item.id === target.id);
    const changes = tracked.changes[target.id] ?? [];
    const versions = versionsOf(tracked, target.id);
    const kind = highlightOf(tracked, target.id);
    const lastMove = [...changes]
      .reverse()
      .find((change) => change.action === "move" && change.source === "ai");
    const added = changes.some(
      (change) => change.action === "insert" && change.source === "ai",
    );
    title = kind ? TITLES[kind] : "Change history";

    body = (
      <>
        {versions.length > 0 && (
          <ol className="space-y-2">
            {versions.map((version, index) => {
              const current =
                block !== undefined &&
                index === versions.length - 1 &&
                sameContent(version.block, block);
              return (
                <li
                  key={index}
                  className={`rounded-md border p-2 ${current ? "border-gray-900" : "border-gray-200"}`}
                >
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <span className="truncate text-xs font-medium text-gray-500">
                      {version.source === "original"
                        ? "Original"
                        : version.source === "you"
                          ? `You: ${version.label}`
                          : version.label}
                    </span>
                    {current ? (
                      <span className="text-xs font-semibold text-gray-900">
                        Current
                      </span>
                    ) : (
                      block &&
                      !sameContent(version.block, block) && (
                        <button
                          type="button"
                          disabled={readOnly}
                          className={buttonClass}
                          onClick={() =>
                            props.onRestoreVersion({
                              ...version.block,
                              id: block.id,
                            })
                          }
                        >
                          <RotateCcw size={12} aria-hidden /> Use this
                        </button>
                      )
                    )}
                  </div>
                  <BlockText block={version.block} />
                </li>
              );
            })}
          </ol>
        )}
        {lastMove && (
          <p className="mt-2 text-xs text-gray-600">
            Moved{lastMove.reason ? `: ${lastMove.reason}` : ""}
          </p>
        )}
      </>
    );
    footer = (
      <>
        {added && (
          <button
            type="button"
            disabled={readOnly}
            className={buttonClass}
            onClick={() => props.onRemoveAddition(target.id)}
          >
            <Undo2 size={12} aria-hidden /> Remove addition
          </button>
        )}
        {lastMove && (
          <button
            type="button"
            disabled={readOnly}
            className={buttonClass}
            onClick={() => props.onMoveBack(target.id, lastMove.fromAfterId)}
          >
            <Undo2 size={12} aria-hidden /> Move back
          </button>
        )}
        {kind && (
          <button
            type="button"
            className={buttonClass}
            onClick={() => props.onReviewed(target.id)}
          >
            <Check size={12} aria-hidden /> Mark reviewed
          </button>
        )}
      </>
    );
  }

  return (
    <div
      ref={ref}
      role="dialog"
      aria-label={title}
      tabIndex={-1}
      className="absolute z-20 rounded-lg border border-gray-200 bg-white p-3 shadow-lg outline-none"
      style={{ top: position.top, left: position.left, width: position.width }}
    >
      <div className="mb-2 flex items-center justify-between gap-2">
        <h2 className="flex items-center gap-1.5 text-sm font-semibold">
          <History size={14} aria-hidden /> {title}
        </h2>
        <button
          type="button"
          aria-label="Close"
          onClick={onClose}
          className="rounded p-1 text-gray-500 hover:bg-gray-100"
        >
          <X size={14} aria-hidden />
        </button>
      </div>
      <div className="max-h-72 overflow-y-auto">{body}</div>
      {readOnly && (
        <p className="mt-2 text-xs text-gray-500">
          You can restore versions once the AI finishes.
        </p>
      )}
      {footer && <div className="mt-3 flex flex-wrap gap-2">{footer}</div>}
    </div>
  );
}
