import shutil

import pytest

from archie.knowledge import KNOWLEDGE_DIR, KnowledgeError, load_knowledge


def broken_copy(tmp_path, filename, old, new):
    """Copy of the real knowledge files with one change in one file."""
    directory = tmp_path / "knowledge"
    shutil.copytree(KNOWLEDGE_DIR, directory)
    path = directory / filename
    path.write_text(path.read_text().replace(old, new, 1))
    return directory


def test_real_files_load():
    knowledge = load_knowledge()
    assert len(knowledge.styles) == 10
    assert len(knowledge.tactics) == 27
    assert len(knowledge.signals) == 8


def test_rating_out_of_range_is_rejected(tmp_path):
    directory = broken_copy(tmp_path, "styles.yaml", "simplicity: 5", "simplicity: 6")
    with pytest.raises(KnowledgeError, match="styles.yaml, entry 'layered'"):
        load_knowledge(directory)


def test_duplicate_id_is_rejected(tmp_path):
    directory = broken_copy(tmp_path, "styles.yaml", "id: modular_monolith", "id: layered")
    with pytest.raises(KnowledgeError, match="duplicate id"):
        load_knowledge(directory)


def test_signal_with_unknown_style_is_rejected(tmp_path):
    directory = broken_copy(tmp_path, "signals.yaml", "microkernel: 1.5", "plugin_style: 1.5")
    with pytest.raises(KnowledgeError, match="unknown style 'plugin_style'"):
        load_knowledge(directory)


def test_tactics_for_returns_matching_tactics():
    tactics = load_knowledge().tactics_for(["security", "availability"])
    assert {tactic.attribute for tactic in tactics} == {"security", "availability"}
    assert len(tactics) == 8
