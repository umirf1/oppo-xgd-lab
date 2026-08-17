"""Project-local raw, Parquet and DuckDB persistence."""

from __future__ import annotations

import json
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pandas as pd

from .models import ParseResult, Project


def _database_path(project: Project) -> Path:
    return project.path / "project.duckdb"


def initialise_database(project: Project) -> None:
    """Create the small import catalogue used to find processed snapshots."""
    with duckdb.connect(str(_database_path(project))) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS imports (
                import_id VARCHAR PRIMARY KEY,
                created_at TIMESTAMP,
                provider VARCHAR,
                data_level VARCHAR,
                source_name VARCHAR,
                raw_path VARCHAR,
                processed_path VARCHAR,
                registry_path VARCHAR,
                row_count INTEGER,
                quality_json VARCHAR
            )
            """
        )


def store_raw_upload(project: Project, uploaded_path: Path, original_name: str) -> Path:
    """Copy an uploaded file into the project's immutable raw directory."""
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    destination = project.path / "raw" / f"{stamp}_{Path(original_name).name}"
    shutil.copy2(uploaded_path, destination)
    return destination


def _save_import(
    project: Project,
    source_path: Path,
    source_name: str,
    result: ParseResult,
) -> str:
    """Persist one validated provider import and return its import id."""
    initialise_database(project)
    import_id = uuid.uuid4().hex
    processed_path = project.path / "processed" / f"{import_id}_{result.data_level}_matches.parquet"
    registry_path = project.path / "processed" / f"{import_id}_metric_registry.parquet"
    result.matches.to_parquet(processed_path, index=False)
    result.registry.to_parquet(registry_path, index=False)
    with duckdb.connect(str(_database_path(project))) as connection:
        connection.execute(
            "INSERT INTO imports VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                import_id,
                datetime.now(UTC).replace(tzinfo=None),
                result.provider,
                result.data_level,
                source_name,
                str(source_path),
                str(processed_path),
                str(registry_path),
                len(result.matches),
                json.dumps(result.quality, default=str),
            ],
        )
    return import_id


def save_team_import(
    project: Project,
    source_path: Path,
    source_name: str,
    result: ParseResult,
) -> str:
    """Persist a validated team import."""
    if result.data_level != "team":
        raise ValueError("Expected a team-level parse result.")
    return _save_import(project, source_path, source_name, result)


def save_player_import(
    project: Project,
    source_path: Path,
    source_name: str,
    result: ParseResult,
) -> str:
    """Persist a validated player import."""
    if result.data_level != "player":
        raise ValueError("Expected a player-level parse result.")
    return _save_import(project, source_path, source_name, result)


def list_imports(project: Project, *, data_level: str = "team") -> pd.DataFrame:
    """Return newest imports first."""
    initialise_database(project)
    with duckdb.connect(str(_database_path(project))) as connection:
        return connection.execute(
            "SELECT * FROM imports WHERE data_level = ? ORDER BY created_at DESC",
            [data_level],
        ).df()


def load_team_import(project: Project, import_id: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """Load one processed team import, defaulting to the newest."""
    imports = list_imports(project)
    if imports.empty:
        raise FileNotFoundError("No team import exists for this project.")
    row = imports.iloc[0] if import_id is None else imports.loc[imports["import_id"] == import_id].iloc[0]
    matches = pd.read_parquet(row["processed_path"])
    registry = pd.read_parquet(row["registry_path"])
    quality = json.loads(row["quality_json"])
    return matches, registry, quality


def load_player_import(
    project: Project, import_id: str | None = None
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """Load one processed player import, defaulting to the newest."""
    imports = list_imports(project, data_level="player")
    if imports.empty:
        raise FileNotFoundError("No player import exists for this project.")
    row = imports.iloc[0] if import_id is None else imports.loc[imports["import_id"] == import_id].iloc[0]
    players = pd.read_parquet(row["processed_path"])
    registry = pd.read_parquet(row["registry_path"])
    quality = json.loads(row["quality_json"])
    return players, registry, quality


def load_player_positions(project: Project, player_names: list[str]) -> pd.DataFrame:
    """Load analyst-maintained position groups, defaulting to Unassigned."""
    import yaml

    path = project.path / "mappings" / "player_positions.yaml"
    values: dict[str, str] = {}
    if path.exists():
        values = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return pd.DataFrame(
        {
            "player_name": sorted(player_names),
            "position_group": [values.get(name, "Unassigned") for name in sorted(player_names)],
        }
    )


def save_player_positions(project: Project, positions: pd.DataFrame) -> None:
    """Save editable player position groups as project-local YAML."""
    import yaml

    path = project.path / "mappings" / "player_positions.yaml"
    values = dict(zip(positions["player_name"], positions["position_group"], strict=True))
    path.write_text(yaml.safe_dump(values, sort_keys=True, allow_unicode=True), encoding="utf-8")
