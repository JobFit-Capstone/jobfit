from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# name: the person's name. contact: one line of contact details.
# section: a heading such as "Experience". entry: a bold line for a role,
# school, or project. subentry: the italic line under an entry.
# bullet: one achievement. text: a plain paragraph or a "Label: values" line.
BlockKind = Literal["name", "contact", "section", "entry", "subentry", "bullet", "text"]

MAX_BLOCKS = 400
MAX_BLOCK_TEXT = 1200
MAX_META_TEXT = 120


class ResumeBlock(BaseModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,32}$")
    kind: BlockKind
    text: str = Field(max_length=MAX_BLOCK_TEXT)
    # Right-aligned detail on entry and subentry lines, such as dates or a location.
    meta: str = Field(default="", max_length=MAX_META_TEXT)


class ResumeDocument(BaseModel):
    blocks: list[ResumeBlock] = Field(max_length=MAX_BLOCKS)

    @model_validator(mode="after")
    def unique_ids(self) -> "ResumeDocument":
        ids = [block.id for block in self.blocks]
        if len(ids) != len(set(ids)):
            raise ValueError("Block ids must be unique")
        return self


class EditorDocumentResponse(BaseModel):
    resume_id: UUID
    filename: str | None
    # "pdf" when the layout came from the original PDF, "text" when only the
    # stored text was available.
    source: Literal["pdf", "text"]
    source_page_count: int | None = None
    document: ResumeDocument
    # False when the server has no Claude API key; the chat is then unavailable.
    ai_enabled: bool


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class EditorChatRequest(BaseModel):
    document: ResumeDocument
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=40)
    job_ids: list[UUID] = Field(default_factory=list, max_length=3)
    single_page: bool = False

    @field_validator("message")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message must not be blank")
        return value.strip()


class EditorRenderRequest(BaseModel):
    document: ResumeDocument
    single_page: bool = False


class TargetJob(BaseModel):
    """A job the user tagged in the chat, as given to the model."""

    id: UUID
    title: str
    company: str | None
    location: str | None
    description: str


class AgentQuestion(BaseModel):
    """A question the AI editor asks the user, streamed to the client."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=300)
    # Likely answers the user can pick with one click; empty for open questions.
    options: list[Annotated[str, Field(min_length=1, max_length=100)]] = Field(
        default_factory=list, max_length=4
    )


class DocumentEdit(BaseModel):
    """One change Claude made, streamed to the client as it happens."""

    id: str
    action: Literal["update", "insert", "delete", "move"]
    block_id: str
    # The block's state before the change (update, delete).
    before: ResumeBlock | None = None
    # The block's state after the change (update, insert).
    block: ResumeBlock | None = None
    # Insert and move: the block the change was placed after (None = top).
    # Delete: the block that preceded the deleted one, for showing where it was.
    after_id: str | None = None
    # Move: every block that moved, in order (the block and its children).
    moved_ids: list[str] = Field(default_factory=list)
    # Move: where the moved blocks were before.
    from_after_id: str | None = None
    reason: str = ""
