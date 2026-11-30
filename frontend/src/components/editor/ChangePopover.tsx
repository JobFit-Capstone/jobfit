import { Check, History, Pencil, RotateCcw, Undo2, X } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import type { ResumeBlock } from "../../types/editor";
import {
  highlightOf,
  sameContent,
  versionsOf,
  type RemovedBlock,
  type TrackedDocument,
} from "../../utils/resumeDocument";
import AutoGrowTextarea from "./AutoGrowTextarea";

export type PopoverTarget =
  { type: "block"; id: string } | { type: "removed"; removed: RemovedBlock };

interface Props {
  target: PopoverTarget;
  tracked: TrackedDocument;
  position: { top: number; left: number; width: number };
  // While the AI is editing, versions are shown but can't be changed.
  readOnly: boolean;
  onRestoreVersion: (version: ResumeBlock) => void;
  onEditBlock: (block: ResumeBlock) => void;
  onRemoveAddition: (blockId: string) => void;
  onMoveBack: (blockId: string, fromAfterId: string | null) => void;
  onReviewed: (blockId: string) => void;
  onRestoreRemoved: (removed: RemovedBlock) => void;
  onDismissRemoved: (removed: RemovedBlock) => void;
  onClose: () => void;
}

// Mirror MAX_BLOCK_TEXT and MAX_META_TEXT in backend/dtos/resume_editor_dtos.py.
const MAX_TEXT = 1200;
const MAX_META = 120;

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
  "inline-flex items-center gap-1 rounded-full border-[1.5px] border-line-strong bg-white px-2.5 py-1 text-xs font-bold text-navy hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50";

// Block text is one line; pasted line breaks become spaces.
const oneLine = (value: string) => value.replace(/\s*\n\s*/g, " ");

function BlockEditor({
  block,
  readOnly,
  onSave,
}: {
  block: ResumeBlock;
  readOnly: boolean;
  onSave: (block: ResumeBlock) => void;
}) {
  const [text, setText] = useState(block.text);
  const [meta, setMeta] = useState(block.meta);
  // Entry and subentry lines have right-aligned detail, such as dates.
  const hasMeta = block.kind === "entry" || block.kind === "subentry";
  const updated = {
    ...block,
    text: text.trim(),
    meta: hasMeta ? meta.trim() : block.meta,
  };
  const canSave = !readOnly && updated.text !== "" && !sameContent(updated, block);

  function save() {
    if (canSave) onSave(updated);
  }

  return (
    <form
      className="mb-3 space-y-2"
      onSubmit={(event) => {
        event.preventDefault();
        save();
      }}
    >
      <label className="block space-y-1">
        <span className="text-xs font-medium text-gray-700">Edit this line</span>
        <AutoGrowTextarea
          value={text}
          disabled={readOnly}
          maxLength={MAX_TEXT}
          onChange={(event) => setText(oneLine(event.target.value))}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.nativeEvent.isComposing) {
              event.preventDefault();
              save();
            }
          }}
          className="w-full rounded-xl border-[1.5px] border-line px-2.5 py-1.5 text-sm leading-snug outline-none focus:border-navy disabled:bg-gray-50"
        />
      </label>
      {hasMeta && (
        <label className="block space-y-1">
          <span className="text-xs font-medium text-gray-700">Dates or location</span>
          <input
            type="text"
            value={meta}
            disabled={readOnly}
            maxLength={MAX_META}
            onChange={(event) => setMeta(event.target.value)}
            className="w-full rounded-xl border-[1.5px] border-line px-2.5 py-1.5 text-sm outline-none focus:border-navy disabled:bg-gray-50"
          />
        </label>
      )}
      <div className="flex justify-end">
        <button type="submit" disabled={!canSave} className={buttonClass}>
          <Pencil size={12} aria-hidden /> Save edit
        </button>
      </div>
    </form>
  );
}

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
  let editor: ReactNode = null;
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

    // Keyed by content so the draft resets if the AI changes this line meanwhile.
    editor = block && (
      <BlockEditor
        key={`${block.id}:${block.kind}:${block.text}:${block.meta}`}
        block={block}
        readOnly={readOnly}
        onSave={props.onEditBlock}
      />
    );
    body = (
      <>
        {versions.length > 0 && (
          <p className="mb-1.5 text-xs font-medium text-gray-500">Versions</p>
        )}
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
                  className={`rounded-xl border p-2 ${current ? "border-navy" : "border-line"}`}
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
      className="absolute z-20 rounded-2xl border border-line bg-white p-3.5 shadow-[0_16px_40px_rgba(0,36,78,0.16)] outline-none"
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
          className="rounded-full p-1 text-muted hover:bg-gray-100"
        >
          <X size={14} aria-hidden />
        </button>
      </div>
      {editor}
      <div className="max-h-72 overflow-y-auto">{body}</div>
      {readOnly && (
        <p className="mt-2 text-xs text-gray-500">
          You can edit or restore versions once the AI finishes.
        </p>
      )}
      {footer && <div className="mt-3 flex flex-wrap gap-2">{footer}</div>}
    </div>
  );
}
