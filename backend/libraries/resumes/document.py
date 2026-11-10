"""Edit operations on a resume document, shared by the AI editor and its tests.

A document is an ordered list of blocks. Section headings and entries own the
blocks beneath them, so moving one carries its content along.
"""

import re
import secrets

from dtos.resume_editor_dtos import (
    MAX_BLOCK_TEXT,
    MAX_BLOCKS,
    MAX_META_TEXT,
    BlockKind,
    DocumentEdit,
    ResumeBlock,
    ResumeDocument,
)

BLOCK_KINDS: tuple[BlockKind, ...] = (
    "name", "contact", "section", "entry", "subentry", "bullet", "text",
)
# Kinds that end an entry's group of subentries, bullets, and text.
_ENTRY_BOUNDARY = {"name", "contact", "section", "entry"}


class EditError(ValueError):
    """An edit that cannot be applied; the message is shown to the model."""


def clean_text(value: str, limit: int) -> str:
    """Collapse whitespace, since every block renders as one paragraph."""
    text = re.sub(r"\s+", " ", value).strip()
    if len(text) > limit:
        raise EditError(f"Text is longer than {limit} characters.")
    return text


def describe_block(block: ResumeBlock) -> str:
    line = f"{block.id} ({block.kind}): {block.text}"
    return f"{line}  [meta: {block.meta}]" if block.meta else line


def describe_document(document: ResumeDocument) -> str:
    return "\n".join(describe_block(block) for block in document.blocks)


def group_end(blocks: list[ResumeBlock], index: int) -> int:
    """Index just past the block at `index` and everything nested under it."""
    kind = blocks[index].kind
    if kind == "section":
        boundary = {"name", "contact", "section"}
    elif kind == "entry":
        boundary = _ENTRY_BOUNDARY
    else:
        return index + 1
    end = index + 1
    while end < len(blocks) and blocks[end].kind not in boundary:
        end += 1
    return end


class DocumentEditor:
    """Applies validated edits to a working copy of a document."""

    def __init__(self, document: ResumeDocument):
        self.blocks = [block.model_copy() for block in document.blocks]

    @property
    def document(self) -> ResumeDocument:
        return ResumeDocument(blocks=[block.model_copy() for block in self.blocks])

    def _index(self, block_id: str) -> int:
        for index, block in enumerate(self.blocks):
            if block.id == block_id:
                return index
        raise EditError(f"No block has id {block_id!r}.")

    def _anchor_index(self, after_id: str | None) -> int:
        """Position to insert at, given the block to place things after."""
        return 0 if after_id is None else self._index(after_id) + 1

    def _new_id(self) -> str:
        # Random rather than sequential: the client keeps each block's version
        # history by id, so a deleted block's id must not come back on a later turn.
        existing = {block.id for block in self.blocks}
        while (block_id := f"n{secrets.token_hex(4)}") in existing:
            pass
        return block_id

    def update(
        self,
        edit_id: str,
        block_id: str,
        reason: str,
        text: str | None = None,
        meta: str | None = None,
        kind: BlockKind | None = None,
    ) -> DocumentEdit:
        index = self._index(block_id)
        before = self.blocks[index]
        after = before.model_copy(update={
            "text": before.text if text is None else clean_text(text, MAX_BLOCK_TEXT),
            "meta": before.meta if meta is None else clean_text(meta, MAX_META_TEXT),
            "kind": before.kind if kind is None else kind,
        })
        if not after.text:
            raise EditError("Text cannot be empty; delete the block instead.")
        if after == before:
            raise EditError("The block already has that content.")
        self.blocks[index] = after
        return DocumentEdit(
            id=edit_id, action="update", block_id=block_id,
            before=before, block=after, reason=reason,
        )

    def insert(
        self,
        edit_id: str,
        after_id: str | None,
        kind: BlockKind,
        text: str,
        reason: str,
        meta: str = "",
    ) -> DocumentEdit:
        if len(self.blocks) >= MAX_BLOCKS:
            raise EditError(f"A resume can have at most {MAX_BLOCKS} blocks.")
        position = self._anchor_index(after_id)
        block = ResumeBlock(
            id=self._new_id(), kind=kind,
            text=clean_text(text, MAX_BLOCK_TEXT), meta=clean_text(meta, MAX_META_TEXT),
        )
        if not block.text:
            raise EditError("Text cannot be empty.")
        self.blocks.insert(position, block)
        return DocumentEdit(
            id=edit_id, action="insert", block_id=block.id,
            block=block, after_id=after_id, reason=reason,
        )

    def delete(self, edit_id: str, block_id: str, reason: str) -> DocumentEdit:
        index = self._index(block_id)
        before = self.blocks.pop(index)
        return DocumentEdit(
            id=edit_id, action="delete", block_id=block_id, before=before,
            after_id=self.blocks[index - 1].id if index > 0 else None,
            reason=reason,
        )

    def move(
        self, edit_id: str, block_id: str, after_id: str | None, reason: str
    ) -> DocumentEdit:
        start = self._index(block_id)
        end = group_end(self.blocks, start)
        moved = self.blocks[start:end]
        moved_ids = [block.id for block in moved]
        if after_id in moved_ids:
            raise EditError("A block cannot be moved after itself or its own contents.")
        from_after_id = self.blocks[start - 1].id if start > 0 else None
        if from_after_id == after_id:
            raise EditError("The block is already in that position.")

        self.blocks = self.blocks[:start] + self.blocks[end:]
        position = self._anchor_index(after_id)
        self.blocks[position:position] = moved
        return DocumentEdit(
            id=edit_id, action="move", block_id=block_id, after_id=after_id,
            moved_ids=moved_ids, from_after_id=from_after_id, reason=reason,
        )
