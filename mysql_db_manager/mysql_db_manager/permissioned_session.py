from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from .permissions import RowPermission

class PermissionedSession(Session):
    def __init__(self, user_id=None, user_groups=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._user_id = user_id
        self._user_groups = user_groups or []

    def query(self, *entities, **kwargs):
        q = super().query(*entities, **kwargs)
        for entity in entities:
            if hasattr(entity, 'owner_id'):
                # Filtro soft delete
                q = q.filter(entity.deleted == False)
                # Filtro permessi: join su row_permissions
                q = q.join(
                    RowPermission,
                    and_(
                        RowPermission.table_name == entity.__tablename__,
                        RowPermission.row_id == entity.id,
                        or_(
                            RowPermission.user_id == self._user_id,
                            RowPermission.group_id.in_(self._user_groups)
                        ),
                        RowPermission.permission_type == 'read'
                    )
                )
        return q

    def add(self, instance, _warn=True):
        if hasattr(instance, 'owner_id') and instance.owner_id is None:
            instance.owner_id = self._user_id
        super().add(instance, _warn=_warn)
        # Qui puoi loggare la creazione

    def delete(self, instance):
        if hasattr(instance, 'soft_delete'):
            instance.soft_delete(self._user_id)
            self.add(instance)
        else:
            super().delete(instance)
        # Qui puoi loggare la cancellazione
