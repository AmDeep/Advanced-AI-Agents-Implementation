"""Independent, executable project workflows for each of the 19 portfolio topics."""
from .runner import PROJECTS, discover_projects, run_project, run_all_projects

__all__ = ["PROJECTS", "discover_projects", "run_project", "run_all_projects"]
