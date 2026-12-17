"""Project management for partitioning chats into projects."""

import json
import uuid
import re
from pathlib import Path
from datetime import datetime
from typing import Any
from dataclasses import dataclass, asdict


@dataclass
class Chat:
    """A chat/conversation entry."""
    id: str
    title: str
    subject: str
    project: str
    created_at: str
    files: list[str]
    metadata: dict[str, Any]


@dataclass
class Project:
    """A project containing chats."""
    name: str
    description: str
    chats: list[str]  # chat IDs
    files: list[str]


PROJECTS_FILE = Path(".trama/projects/projects.json")
HERMES_CACHE_DIR = Path.home() / "AppData" / "Local" / "hermes" / "cache" / "pruned"


def load_projects() -> dict[str, Project]:
    """Load projects from JSON file."""
    if not PROJECTS_FILE.exists():
        return {"Geral": Project(
            name="Geral",
            description="Chats sem assunto específico",
            chats=[],
            files=[]
        )}
    
    data = json.loads(PROJECTS_FILE.read_text(encoding="utf-8"))
    projects = {}
    for name, proj_data in data.get("projects", {}).items():
        # Include the project name key as the 'name' field when loading
        proj_data = {"name": name, **proj_data}
        projects[name] = Project(**proj_data)
    return projects


def save_projects(projects: dict[str, Project]) -> None:
    """Save projects to JSON file."""
    PROJECTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "version": "1.0",
        "projects": {name: asdict(proj) for name, proj in projects.items()},
        "next_chat_id": len([c for p in projects.values() for c in p.chats]) + 1
    }
    PROJECTS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def ensure_general_project(projects: dict[str, Project]) -> None:
    """Ensure 'Geral' project exists."""
    if "Geral" not in projects:
        projects["Geral"] = Project(
            name="Geral",
            description="Chats sem assunto específico",
            chats=[],
            files=[]
        )


def list_projects() -> dict[str, Project]:
    """List all projects with their chats."""
    return load_projects()


def create_project(name: str, description: str = "") -> Project:
    """Create a new project."""
    projects = load_projects()
    if name in projects:
        raise ValueError(f"Project '{name}' already exists")
    
    project = Project(
        name=name,
        description=description,
        chats=[],
        files=[]
    )
    projects[name] = project
    save_projects(projects)
    return project


def assign_chat_to_project(chat_id: str, project_name: str) -> bool:
    """Assign a chat to a project."""
    projects = load_projects()
    
    if project_name not in projects:
        raise ValueError(f"Project '{project_name}' does not exist")
    
    # Remove chat from any existing project
    for proj in projects.values():
        if chat_id in proj.chats:
            proj.chats.remove(chat_id)
    
    # Add to new project
    projects[project_name].chats.append(chat_id)
    save_projects(projects)
    return True


def move_uncategorized_to_general(projects: dict[str, Project]) -> int:
    """Move all chats without a subject to 'Geral' project."""
    ensure_general_project(projects)
    moved = 0
    
    for name, project in list(projects.items()):
        if name == "Geral":
            continue
        # Remove chats list temporarily to check each chat
        old_chats = project.chats
        project.chats = []
        
        for chat_id in old_chats:
            # Chats without explicit project assignment go to Geral
            # This is a placeholder - real implementation would check chat metadata
            projects["Geral"].chats.append(chat_id)
            moved += 1
    
    save_projects(projects)
    return moved


def add_files_to_project(project_name: str, files: list[str]) -> Project:
    """Add files to a project."""
    projects = load_projects()
    
    if project_name not in projects:
        raise ValueError(f"Project '{project_name}' does not exist")
    
    project = projects[project_name]
    for f in files:
        if f not in project.files:
            project.files.append(f)
    
    save_projects(projects)
    return project


def get_project_files(project_name: str) -> list[str]:
    """Get files for a project."""
    projects = load_projects()
    if project_name not in projects:
        return []
    return projects[project_name].files


def get_project_chats(project_name: str) -> list[str]:
    """Get chat IDs for a project."""
    projects = load_projects()
    if project_name not in projects:
        return []
    return projects[project_name].chats


def _extract_subject_from_content(content: str) -> str:
    """Extract a subject/topic from chat content."""
    # Look for common patterns indicating subject
    patterns = [
        r'Tarefa:\s*(.+?)(?:\n|$)',
        r'Assunto:\s*(.+?)(?:\n|$)',
        r'Projeto:\s*(.+?)(?:\n|$)',
        r'Foco:\s*(.+?)(?:\n|$)',
        # First line that looks like a title (not too long)
    ]
    
    lines = content.strip().split('\n')
    for line in lines[:10]:  # Check first 10 lines
        clean_line = line.strip('#*- ').strip()
        if clean_line and len(clean_line) < 100:
            # Check if it looks like a title (capitalized, short)
            if clean_line[0].isupper() and '\n' not in clean_line:
                return clean_line
    
    return ""


def scan_chats_from_sessions() -> list[Chat]:
    """Scan existing chats from Hermes session data in cache."""
    chats = []
    
    if not HERMES_CACHE_DIR.exists():
        return chats
    
    # Find session files in cache
    for session_file in HERMES_CACHE_DIR.glob("session_*.json"):
        try:
            data = json.loads(session_file.read_text(encoding="utf-8"))
            
            # Extract chat info from session metadata
            chat_id = data.get("sid", session_file.stem)
            created_at = datetime.fromisoformat(data.get("started", datetime.now().isoformat())).isoformat()
            
            # Try to extract title/subject from context or filename
            title = data.get("title", session_file.stem)
            subject = ""
            
            # For now, extract subject from the filename if it contains useful info
            filename = session_file.stem
            if "trama" in filename.lower():
                # Extract possible project name from filename
                match = re.search(r'tram[a]+_(\w+)', filename)
                if match:
                    subject = match.group(1).replace('_', ' ').title()
            
            chat = Chat(
                id=chat_id,
                title=title,
                subject=subject,
                project="",
                created_at=created_at,
                files=[],
                metadata=data
            )
            chats.append(chat)
        except (json.JSONDecodeError, KeyError, ValueError):
            continue
    
    return chats


def scan_hermes_profile_chats() -> list[Chat]:
    """Scan chats from Hermes profile databases."""
    chats = []
    
    # Check default profile location
    profile_dir = Path.home() / "AppData" / "Local" / "hermes" / "profiles"
    
    if not profile_dir.exists():
        return chats
    
    for profile_subdir in profile_dir.iterdir():
        if not profile_subdir.is_dir():
            continue
        
        # Look for state.db or sessions
        for db_file in profile_subdir.glob("state.db*"):
            try:
                import sqlite3
                
                # Try to read without locking issues
                conn = sqlite3.connect(str(db_file), timeout=5.0)
                conn.execute("PRAGMA busy_timeout=5000")
                
                cursor = conn.cursor()
                
                # Try to get conversation data
                for table in ['conversation', 'chat', 'sessions']:
                    try:
                        cursor.execute(f"SELECT rowid, * FROM {table} LIMIT 20")
                        rows = cursor.fetchall()
                        for row in rows:
                            # Parse conversation data
                            if len(row) >= 3:
                                chat_id = str(row[0])
                                title = str(row[1]) if row[1] else f"chat-{chat_id}"
                                subject = str(row[2]) if row[2] else ""
                                
                                chat = Chat(
                                    id=chat_id,
                                    title=title,
                                    subject=subject,
                                    project="",
                                    created_at=datetime.now().isoformat(),
                                    files=[],
                                    metadata={"table": table}
                                )
                                chats.append(chat)
                    except Exception:
                        pass
            except Exception:
                pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass
    
    return chats


def scan_hermes_profile_chats() -> list[Chat]:
    """Partition chats by subject/topic into projects."""
    # Scan all available chats
    chats = scan_hermes_profile_chats() or scan_chats_from_sessions()
    projects = load_projects()
    ensure_general_project(projects)
    
    partitions = {name: [] for name in projects}
    
    for chat in chats:
        subject = chat.subject.strip() if chat.subject else ""
        
        if subject:
            # Create project from subject if doesn't exist
            if subject not in projects:
                projects[subject] = Project(
                    name=subject,
                    description=f"Chats sobre {subject}",
                    chats=[],
                    files=[]
                )
            projects[subject].chats.append(chat.id)
            partitions[subject].append(chat.id)
        else:
            # No subject -> General
            projects["Geral"].chats.append(chat.id)
            partitions["Geral"].append(chat.id)
    
    save_projects(projects)
    return partitions


def scan_project_files() -> dict[str, list[str]]:
    """Scan project directories for associated files."""
    project_files = {}
    projects = load_projects()
    
    for project_name, project in projects.items():
        files = []
        
        # Check common project directories
        project_dirs = [
            Path.cwd() / project_name.lower().replace(' ', '_').replace('-', '_'),
            Path.cwd() / project_name,
            Path.cwd() / "projects" / project_name.lower().replace(' ', '_'),
        ]
        
        for proj_dir in project_dirs:
            if proj_dir.exists():
                # Find all relevant files
                for ext in ['*.py', '*.yaml', '*.yml', '*.md', '*.txt', '*.json']:
                    for f in proj_dir.rglob(ext):
                        if f.is_file():
                            rel_path = f.relative_to(proj_dir.parent)
                            files.append(str(rel_path))
                
                project.files.extend(files)
        
        project_files[project_name] = project.files
    
    return project_files


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python -m trama.projects <command>")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "list":
        projects = list_projects()
        for name, proj in projects.items():
            print(f"\n{name} ({len(proj.chats)} chats)")
            print(f"  {proj.description}")
            if proj.files:
                print(f"  Files: {', '.join(proj.files)}")
    
    elif cmd == "create":
        if len(sys.argv) < 3:
            print("Usage: python -m trama.projects create <name> [description]")
            sys.exit(1)
        name = sys.argv[2]
        desc = sys.argv[3] if len(sys.argv) > 3 else ""
        create_project(name, desc)
        print(f"✅ Project '{name}' created")
    
    elif cmd == "assign":
        if len(sys.argv) < 4:
            print("Usage: python -m trama.projects assign <chat_id> <project>")
            sys.exit(1)
        chat_id = sys.argv[2]
        project = sys.argv[3]
        assign_chat_to_project(chat_id, project)
        print(f"✅ Chat {chat_id} assigned to {project}")
    
    elif cmd == "generalize":
        projects = load_projects()
        moved = move_uncategorized_to_general(projects)
        print(f"✅ Moved {moved} uncategorized chats to General")
    
    elif cmd == "files":
        if len(sys.argv) < 3:
            print("Usage: python -m trama.projects files <project>")
            sys.exit(1)
        project = sys.argv[2]
        files = get_project_files(project)
        print(f"Files in {project}:")
        for f in files:
            print(f"  {f}")
    
    elif cmd == "scan":
        chats = scan_hermes_profile_chats()
        print(f"Found {len(chats)} chats")
        partitions = partition_chats()
        print(f"Partitioned into {len(partitions)} projects:")
        for name, chat_ids in partitions.items():
            print(f"  {name}: {len(chat_ids)} chats")
    
    elif cmd == "scan-files":
        files = scan_project_files()
        print("Project files:")
        for name, f in files.items():
            print(f"  {name}: {len(f)} files")
    
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)