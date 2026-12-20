from typing import Dict, List

from changeflow.models import Permission, PermissionAssignment, Role, User
from changeflow.repositories.interfaces import IPermissionRepository


class CacheService:
    """In-memory reference cache eliminating repetitive DB lookups for static tables."""

    def __init__(self, permission_repo: IPermissionRepository) -> None:
        self._permission_repo = permission_repo
        self.roles: List[Role] = []
        self.permissions: List[Permission] = []
        self.permission_assignments: List[PermissionAssignment] = []
        self.users_by_username: Dict[str, User] = {}
        self.refresh_count: int = 0
        self.refresh()

    def refresh(self) -> None:
        self.roles = self._permission_repo.get_roles()
        self.permissions = self._permission_repo.get_permissions()
        self.permission_assignments = self._permission_repo.get_permission_assignments()
        self.users_by_username = {
            u.username: u for u in self._permission_repo.get_users()
        }
        self.refresh_count += 1
