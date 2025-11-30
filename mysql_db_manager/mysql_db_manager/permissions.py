from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import declared_attr, relationship
import datetime
from sqlalchemy.ext.declarative import declarative_base
Base = declarative_base()

class ProtectedRowMixin:
    @declared_attr
    def owner_id(cls):
        return Column(Integer, ForeignKey('users.id'), nullable=True)
    deleted = Column(Boolean, default=False)
    deleted_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    def soft_delete(self, user_id):
        self.deleted = True
        self.deleted_by = user_id
        self.deleted_at = datetime.datetime.utcnow()

class RowPermission(Base):
    __tablename__ = 'row_permissions'
    id = Column(Integer, primary_key=True)
    table_name = Column(String(64))
    row_id = Column(Integer)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    group_id = Column(Integer, ForeignKey('groups.id'), nullable=True)
    permission_type = Column(String(16))  # 'read', 'write', ecc.
    granted_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    granted_at = Column(DateTime, default=datetime.datetime.utcnow)

    @classmethod
    def get_all_permissions(cls, session):
        """Restituisce tutti i permessi presenti nel db."""
        return session.query(cls).all()

    @classmethod
    def get_permissions_for_row(cls, session, table_name, row_id):
        """Restituisce tutti i permessi per una specifica riga."""
        return session.query(cls).filter_by(table_name=table_name, row_id=row_id).all()

    @classmethod
    def get_permissions_for_user(cls, session, user_id):
        """Restituisce tutti i permessi assegnati a un utente."""
        return session.query(cls).filter_by(user_id=user_id).all()

    @classmethod
    def get_permissions_for_group(cls, session, group_id):
        """Restituisce tutti i permessi assegnati a un gruppo."""
        return session.query(cls).filter_by(group_id=group_id).all()

    @classmethod
    def get_permissions_for_table(cls, session, table_name):
        """Restituisce tutti i permessi per una tabella."""
        return session.query(cls).filter_by(table_name=table_name).all()

    @staticmethod
    def is_admin(session, user_id, group_ids):
        # Controlla se l'utente è nel gruppo admins
        from sqlalchemy import select
        if not group_ids:
            return False
        res = session.execute(
            select([1]).select_from(session.bind.table('groups')).where(
                session.bind.table('groups').c.name == 'admins',
            ).where(
                session.bind.table('groups').c.id.in_(group_ids)
            )
        ).first()
        return bool(res)

    @classmethod
    def grant(cls, session, table_name, row_id, permission_type, granted_by, user_id=None, group_id=None):
        # Solo admin o owner può concedere permessi
        if not cls.is_admin(session, granted_by, session._user_groups):
            raise PermissionError('Solo admin può concedere permessi')
        perm = cls(
            table_name=table_name,
            row_id=row_id,
            user_id=user_id,
            group_id=group_id,
            permission_type=permission_type,
            granted_by=granted_by
        )
        session.add(perm)
        session.commit()
        return perm

    @classmethod
    def revoke(cls, session, table_name, row_id, permission_type, user_id=None, group_id=None):
        # Solo admin può revocare permessi
        if not cls.is_admin(session, session._user_id, session._user_groups):
            raise PermissionError('Solo admin può revocare permessi')
        q = session.query(cls).filter_by(
            table_name=table_name,
            row_id=row_id,
            permission_type=permission_type,
            user_id=user_id,
            group_id=group_id
        )
        q.delete()
        session.commit()

    @classmethod
    def update_permission(cls, session, table_name, row_id, permission_type, new_type, user_id=None, group_id=None):
        # Solo admin può modificare permessi
        if not cls.is_admin(session, session._user_id, session._user_groups):
            raise PermissionError('Solo admin può modificare permessi')
        perm = session.query(cls).filter_by(
            table_name=table_name,
            row_id=row_id,
            permission_type=permission_type,
            user_id=user_id,
            group_id=group_id
        ).first()
        if perm:
            perm.permission_type = new_type
            session.commit()
        return perm

    @classmethod
    def check(cls, session, table_name, row_id, permission_type, user_id, group_ids):
        # Gli admin hanno sempre tutti i permessi
        if cls.is_admin(session, user_id, group_ids):
            return True
        q = session.query(cls).filter_by(
            table_name=table_name,
            row_id=row_id,
            permission_type=permission_type
        ).filter(
            (cls.user_id == user_id) | (cls.group_id.in_(group_ids))
        )
        return session.query(q.exists()).scalar()
