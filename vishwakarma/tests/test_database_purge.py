import pytest
import os
import sqlite3
from vishwakarma.app.models.database import DatabaseManager
from vishwakarma.app.models.schemas import ProjectMetadata, WorkflowState

@pytest.fixture
def db_manager(tmp_path):
    db_path = tmp_path / "test_vishwakarma.db"
    return DatabaseManager(str(db_path))

def test_purge_all_data(db_manager):
    # 1. create some data
    project = ProjectMetadata(
        id=None,
        name="Test Project",
        domain="Test Domain",
        constraints="None",
        current_state=WorkflowState.DRAFT,
        confirmed_intent="Test Intent",
        is_macro=False,
        sub_strategies=[],
        selected_sub_strategy=None,
        stakeholder=None
    )
    
    project_id = db_manager.create_project(project)
    
    # 2. verify data exists
    projects = db_manager.list_projects()
    assert len(projects) == 1
    assert projects[0].id == project_id
    
    # 3. access db directly to verify sequence
    with sqlite3.connect(db_manager.db_path) as conn:
        cursor = conn.execute("SELECT seq FROM sqlite_sequence WHERE name='projects'")
        row = cursor.fetchone()
        assert row is not None
        assert row[0] >= 1

    # 4. purge data
    db_manager.purge_all_data()
    
    # 5. verify data is gone
    projects = db_manager.list_projects()
    assert len(projects) == 0
    
    # 6. verify sequence is reset (or row is gone)
    with sqlite3.connect(db_manager.db_path) as conn:
        cursor = conn.execute("SELECT seq FROM sqlite_sequence WHERE name='projects'")
        row = cursor.fetchone()
        # If sequence is reset by DELETE FROM sqlite_sequence, the row should be gone or 0
        assert row is None or row[0] == 0

if __name__ == "__main__":
    # Manually run if executed as script
    # setup
    import shutil
    test_db = "test_manual_purge.db"
    if os.path.exists(test_db):
        os.remove(test_db)
        
    mgr = DatabaseManager(test_db)
    
    # run test logic adapted for manual run
    proj = ProjectMetadata(
        id=None,
        name="Manual Test",
        domain="D",
        constraints="C",
        current_state=WorkflowState.DRAFT,
        confirmed_intent="I",
        is_macro=False,
        sub_strategies=[],
        selected_sub_strategy=None,
        stakeholder=None
    )
    mgr.create_project(proj)
    print(f"Projects before purge: {len(mgr.list_projects())}")
    
    mgr.purge_all_data()
    print(f"Projects after purge: {len(mgr.list_projects())}")
    
    if os.path.exists(test_db):
        os.remove(test_db)
    print("Test Complete")
