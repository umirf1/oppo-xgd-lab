"""Create and discover local analysis projects."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from .config import PROJECTS_ROOT
from .models import Project


def slugify(value: str) -> str:
    """Return a filesystem-safe project slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return slug or "project"


def create_project(
    team_name: str,
    season: str,
    competition: str,
    *,
    root: Path = PROJECTS_ROOT,
) -> Project:
    """Create or reopen a project and its required local directories."""
    slug = slugify(f"{team_name}-{season}")
    path = root / slug
    for directory in ("raw", "processed", "reports", "mappings"):
        (path / directory).mkdir(parents=True, exist_ok=True)
    metadata = {
        "slug": slug,
        "team_name": team_name.strip(),
        "season": season.strip(),
        "competition": competition.strip(),
    }
    with (path / "project.yaml").open("w", encoding="utf-8") as handle:
        yaml.safe_dump(metadata, handle, sort_keys=False)
    return Project(path=path, **metadata)


def list_projects(*, root: Path = PROJECTS_ROOT) -> list[Project]:
    """List valid projects sorted by team and season."""
    if not root.exists():
        return []
    projects: list[Project] = []
    for metadata_path in root.glob("*/project.yaml"):
        try:
            metadata = yaml.safe_load(metadata_path.read_text(encoding="utf-8")) or {}
            projects.append(Project(path=metadata_path.parent, **metadata))
        except (OSError, TypeError, yaml.YAMLError):
            continue
    return sorted(projects, key=lambda project: (project.team_name, project.season))


def get_project(slug: str, *, root: Path = PROJECTS_ROOT) -> Project | None:
    """Return a project by slug when it exists."""
    return next((project for project in list_projects(root=root) if project.slug == slug), None)
