import sqlite3
import json
from typing import List, Optional
from vishwakarma.app.models.schemas import ProjectMetadata, WorkflowState, Stakeholder

class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            # projects table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    constraints TEXT,
                    current_state TEXT,
                    research_text TEXT,
                    confirmed_intent TEXT,
                    is_macro INTEGER,
                    sub_strategies_json TEXT,
                    selected_sub_strategy TEXT,
                    stakeholder TEXT
                )
            """)
            
            # Simple migration for projects
            cursor = conn.execute("PRAGMA table_info(projects)")
            columns = [info[1] for info in cursor.fetchall()]
            if "research_text" not in columns:
                conn.execute("ALTER TABLE projects ADD COLUMN research_text TEXT")
            if "sub_strategies_json" not in columns:
                conn.execute("ALTER TABLE projects ADD COLUMN sub_strategies_json TEXT")

            # artifacts table with context (stakeholder)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS artifacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER,
                    type TEXT,
                    context TEXT,
                    version INTEGER,
                    content TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(project_id) REFERENCES projects(id)
                )
            """)
            
            # Migration for artifacts context
            cursor = conn.execute("PRAGMA table_info(artifacts)")
            art_columns = [info[1] for info in cursor.fetchall()]
            if "context" not in art_columns:
                conn.execute("ALTER TABLE artifacts ADD COLUMN context TEXT")

    def create_project(self, project: ProjectMetadata) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "INSERT INTO projects (name, domain, constraints, current_state) VALUES (?, ?, ?, ?)",
                (project.name, project.domain, project.constraints, project.current_state.value)
            )
            return cursor.lastrowid

    def update_project(self, project: ProjectMetadata):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """UPDATE projects SET 
                   name=?, domain=?, constraints=?, current_state=?, research_text=?, 
                   confirmed_intent=?, is_macro=?, sub_strategies_json=?, 
                   selected_sub_strategy=?, stakeholder=? 
                   WHERE id=?""",
                (project.name, project.domain, project.constraints, 
                 project.current_state.value, project.research_text, project.confirmed_intent, 
                 1 if project.is_macro else 0, json.dumps(project.sub_strategies),
                 project.selected_sub_strategy, 
                 project.stakeholder if project.stakeholder else None, project.id)
            )

    def save_artifact(self, project_id: int, type: str, version: int, content: dict, context: Optional[str] = None):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO artifacts (project_id, type, version, content, context) VALUES (?, ?, ?, ?, ?)",
                (project_id, type, version, json.dumps(content), context)
            )

    def get_latest_artifact(self, project_id: int, type: str, context: Optional[str] = None) -> Optional[dict]:
        with sqlite3.connect(self.db_path) as conn:
            query = "SELECT content FROM artifacts WHERE project_id=? AND type=?"
            params = [project_id, type]
            if context:
                query += " AND context=?"
                params.append(context)
            else:
                query += " AND (context IS NULL OR context='')"
            
            query += " ORDER BY version DESC LIMIT 1"
            cursor = conn.execute(query, params)
            row = cursor.fetchone()
            return json.loads(row[0]) if row else None
            
    def list_artifacts(self, project_id: int, type: Optional[str] = None) -> List[dict]:
        """Returns metadata and basic info about artifacts, used for status tracking."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            query = "SELECT type, context, version, created_at FROM artifacts WHERE project_id=?"
            params = [project_id]
            if type:
                query += " AND type=?"
                params.append(type)
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def list_projects(self) -> List[ProjectMetadata]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM projects")
            projects = []
            for row in cursor.fetchall():
                sub_strats = []
                try:
                    raw_subs = row['sub_strategies_json']
                    if raw_subs:
                        sub_strats = json.loads(raw_subs)
                except Exception:
                    sub_strats = []

                projects.append(ProjectMetadata(
                    id=row['id'],
                    name=row['name'],
                    domain=row['domain'],
                    constraints=row['constraints'],
                    current_state=WorkflowState(row['current_state']) if row['current_state'] else WorkflowState.DRAFT,
                    research_text=row['research_text'] or "",
                    confirmed_intent=row['confirmed_intent'],
                    is_macro=bool(row['is_macro']),
                    sub_strategies=sub_strats,
                    selected_sub_strategy=row['selected_sub_strategy'],
                    stakeholder=row['stakeholder'] if row['stakeholder'] else None
                ))
            return projects

    def delete_project(self, project_id: int):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM artifacts WHERE project_id=?", (project_id,))
            conn.execute("DELETE FROM projects WHERE id=?", (project_id,))

    def purge_all_data(self):
        """Factory reset: Delete all projects and artifacts and reset sequences."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM artifacts")
            conn.execute("DELETE FROM projects")
            conn.execute("DELETE FROM sqlite_sequence WHERE name='projects'")
            conn.execute("DELETE FROM sqlite_sequence WHERE name='artifacts'")
