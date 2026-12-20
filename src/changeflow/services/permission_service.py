from typing import Dict, Optional, Set

from changeflow.models import User
from changeflow.services.cache_service import CacheService


class PermissionService:
    """Resolves RBAC permission checks in O(1) using CacheService."""

    def __init__(self, cache_service: CacheService) -> None:
        self._cache = cache_service
        self._roles_by_permission_key: Dict[str, Set[int]] = {}
        self.sync_from_cache()

    def sync_from_cache(self) -> None:
        self._roles_by_permission_key.clear()
        id_to_key = {p.permission_id: p.key for p in self._cache.permissions}
        for key in id_to_key.values():
            self._roles_by_permission_key[key] = set()
        for assignment in self._cache.permission_assignments:
            key = id_to_key.get(assignment.permission_id)
            if key:
                self._roles_by_permission_key[key].add(assignment.role_id)

    def get_user(self, username: str) -> Optional[User]:
        return self._cache.users_by_username.get(username)

    def has_permission(self, username: str, permission_key: str) -> bool:
        user = self.get_user(username)
        if user is None:
            return False
        allowed_roles = self._roles_by_permission_key.get(permission_key, set())
        return user.role_id in allowed_roles
