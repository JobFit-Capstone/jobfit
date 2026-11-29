import pytest
from pydantic import ValidationError

from dtos.resume_editor_dtos import ResumeBlock, ResumeDocument
from libraries.resumes.document import DocumentEditor, EditError, describe_document


def ids(editor: DocumentEditor) -> list[str]:
    return [block.id for block in editor.blocks]


def test_update_records_previous_and_new_versions(sample_document):
    editor = DocumentEditor(sample_document)

    edit = editor.update("t1", "b8", "Fixed wording", text="  Built   REST\nendpoints. ")

    assert edit.action == "update"
    assert edit.before.text.startswith("Built REST endpoints that connect")
    assert edit.block.text == "Built REST endpoints."  # whitespace collapsed
    assert editor.blocks[7].text == "Built REST endpoints."
    # The caller's document is not modified.
    assert sample_document.blocks[7].text.startswith("Built REST endpoints that connect")


def test_update_can_change_kind_and_meta(sample_document):
    editor = DocumentEditor(sample_document)

    edit = editor.update("t1", "b12", "Added dates", meta="2022 – 2026", kind="entry")

    assert (edit.block.kind, edit.block.meta, edit.block.text) == ("entry", "2022 – 2026", "B.S. Computer Science")


@pytest.mark.parametrize("changes, message", [
    ({"text": "Platform Team"}, "already has that content"),
    ({"text": "   "}, "cannot be empty"),
    ({"text": "x" * 1201}, "longer than"),
])
def test_update_rejects_no_op_empty_and_oversized_text(sample_document, changes, message):
    editor = DocumentEditor(sample_document)
    with pytest.raises(EditError, match=message):
        editor.update("t1", "b7", "reason", **changes)


def test_unknown_block_is_an_edit_error(sample_document):
    with pytest.raises(EditError, match="No block has id 'b99'"):
        DocumentEditor(sample_document).delete("t1", "b99", "reason")


def test_insert_after_a_block_and_at_the_top(sample_document):
    editor = DocumentEditor(sample_document)

    first = editor.insert("t1", "b9", "bullet", "Wrote integration tests.", "Added detail")
    second = editor.insert("t2", None, "text", "Open to relocation", "Added note")

    assert ids(editor)[0] == second.block.id
    assert ids(editor)[ids(editor).index("b9") + 1] == first.block.id
    assert first.after_id == "b9" and second.after_id is None


def test_new_ids_are_unique_and_valid(sample_document):
    editor = DocumentEditor(sample_document)
    new_ids = {editor.insert(f"t{i}", None, "text", "x", "r").block.id for i in range(50)}
    assert len(new_ids) == 50
    assert not new_ids & {block.id for block in sample_document.blocks}
    ResumeDocument(blocks=editor.blocks)  # ids pass the document's validation


def test_delete_remembers_the_previous_neighbour(sample_document):
    editor = DocumentEditor(sample_document)

    edit = editor.delete("t1", "b9", "Removed duplicate")

    assert edit.before.id == "b9"
    assert edit.after_id == "b8"
    assert "b9" not in ids(editor)


def test_move_section_carries_its_content(sample_document):
    editor = DocumentEditor(sample_document)

    edit = editor.move("t1", "b10", "b4", "Education first for a new graduate")

    assert edit.moved_ids == ["b10", "b11", "b12"]
    assert edit.from_after_id == "b9"
    assert ids(editor)[3:10] == ["b4", "b10", "b11", "b12", "b5", "b6", "b7"]


def test_move_entry_carries_its_subentry_and_bullets_but_stops_at_the_section(sample_document):
    editor = DocumentEditor(sample_document)

    edit = editor.move("t1", "b6", "b12", "Reordered")

    assert edit.moved_ids == ["b6", "b7", "b8", "b9"]
    assert ids(editor)[ids(editor).index("b12") + 1:][:4] == ["b6", "b7", "b8", "b9"]


@pytest.mark.parametrize("after_id, message", [
    ("b11", "after itself"),
    ("b9", "already in that position"),
])
def test_move_rejects_impossible_positions(sample_document, after_id, message):
    with pytest.raises(EditError, match=message):
        DocumentEditor(sample_document).move("t1", "b10", after_id, "reason")


def test_document_rejects_duplicate_ids():
    with pytest.raises(ValidationError, match="unique"):
        ResumeDocument(blocks=[
            ResumeBlock(id="b1", kind="text", text="a"),
            ResumeBlock(id="b1", kind="text", text="b"),
        ])


def test_describe_document_lists_ids_kinds_and_meta(sample_document):
    lines = describe_document(sample_document).splitlines()
    assert lines[0] == "b1 (name): Jane Doe"
    assert lines[5] == "b6 (entry): Software Engineer Intern, Acme Corp  [meta: Jun 2025 – Aug 2025]"
