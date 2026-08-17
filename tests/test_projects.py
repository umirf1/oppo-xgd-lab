from pathlib import Path

from src.oppo_xgd_lab.projects import create_project, list_projects


def test_create_project_builds_local_structure(tmp_path: Path) -> None:
    project = create_project("Arsenal", "2025-26", "Premier League", root=tmp_path)

    assert project.slug == "arsenal-2025-26"
    assert (project.path / "raw").is_dir()
    assert (project.path / "processed").is_dir()
    assert (project.path / "reports").is_dir()
    assert list_projects(root=tmp_path) == [project]
