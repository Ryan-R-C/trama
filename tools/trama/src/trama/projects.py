"""Project management for partitioning chats into projects."""

import json
import uuid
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
    
    for name, project in projects.items():
        if name == "Geral":
            continue
        # Check chats without subject (empty string or "Geral")
        chats_to_move = []
        for chat_id in project.chats:
            # In a real implementation, we'd check the chat's subject
            # For now, we'll move chats that don't have an explicit subject
            pass
    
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


def scan_chats_from_sessions() -> list[Chat]:
    """Scan existing chats from Hermes session data."""
    # This would integrate with Hermes session storage
    # For now, return empty list
    return []


def partition_chats() -> dict[str, list[str]]:
    """Partition chats by subject/topic into projects."""
    chats = scan_chats_from_sessions()
    projects = load_projects()
    ensure_general_project(projects)
    
    partitions = {name: [] for name in projects}
    
    for chat in chats:
        if chat.subject and chat.subject.strip():
            # Create project from subject if doesn't exist
            subject = chat.subject.strip()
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
    
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)