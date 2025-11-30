from sqlalchemy import create_engine, Table
from sqlalchemy.orm import sessionmaker
from .config import DB_CONFIG
from .models import Base, User, Group, UserGroup
from .orm_manager import ORMManager

class MySQLDBManager:
    """
    Classe principale che centralizza connessione, session, ORMManager, modelli e CRUD utenti/gruppi.
    """
    def __init__(self, config=None):
        cfg = config or DB_CONFIG
        self.engine = create_engine(
            f"mysql+pymysql://{cfg['user']}:{cfg['password']}@{cfg['host']}:{cfg['port']}/{cfg['database']}",
            echo=cfg.get('echo', False)
        )
        Base.metadata.create_all(self.engine)
        # Crea anche la tabella RowPermission se non già presente
        try:
            from .permissions import RowPermission
            if hasattr(RowPermission, '__table__'):
                RowPermission.__table__.create(self.engine, checkfirst=True)
        except Exception as e:
            print(f"[WARN] Impossibile creare la tabella row_permissions: {e}")
        self.Session = sessionmaker(bind=self.engine)
        self.orm = ORMManager(self.engine)
        # Esponi ORMManager, Base, Table come attributi
        self.ORMManager = ORMManager
        self.Base = Base
        self.Table = Table
        self.User = User
        self.Group = Group
        self.UserGroup = UserGroup

    def init_db_schema(self, schema_path=None):
        """
        Inizializza il database eseguendo lo schema SQL di base (users, groups, user_groups).
        Se schema_path non è fornito, usa schema.sql nella stessa cartella del modulo.
        Dopo la creazione, aggiunge l'utente admin con password admin1234 se non esiste.
        """
        import os
        import hashlib
        if schema_path is None:
            schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
        with open(schema_path, encoding='utf-8') as f:
            sql = f.read()
        with self.engine.connect() as conn:
            for statement in sql.split(';'):
                stmt = statement.strip()
                if stmt:
                    conn.execute(stmt)
            conn.commit()
        # Crea utente admin e gruppo admins se non esistono, e collega admin al gruppo
        session = self.Session()
        try:
            from sqlalchemy import select
            # Crea gruppo admins se non esiste
            group = session.execute(select(self.Group).where(self.Group.name == 'admins')).scalar_one_or_none()
            if not group:
                group = self.Group(name='admins')
                session.add(group)
                session.commit()
            # Crea utente admin se non esiste
            admin = session.execute(select(self.User).where(self.User.username == 'admin')).scalar_one_or_none()
            if not admin:
                password = 'admin1234'
                import hashlib
                password_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()
                admin = self.User(username='admin', password_hash=password_hash)
                session.add(admin)
                session.commit()
            # Collega admin al gruppo admins se non già associato
            if group not in admin.groups:
                admin.groups.append(group)
                session.commit()
        finally:
            session.close()

    # CRUD UTENTI/GROUPS

    def add_user(self, username, email, group_names=None):
        reserved = {'admin', 'admins', 'administrator', 'root', 'superuser'}
        if username.lower() in reserved:
            return None, f"Il nome utente '{username}' è riservato e non può essere usato."
        session = self.Session()
        try:
            user = User(username=username, email=email)
            if group_names:
                groups = session.query(Group).filter(Group.name.in_(group_names)).all()
                user.groups = groups
            session.add(user)
            session.commit()
            return user
        except Exception as e:
            session.rollback()
            return None, str(e)
        finally:
            session.close()


    def add_group(self, name):
        reserved = {'admin', 'admins', 'administrator', 'root', 'superuser'}
        if name.lower() in reserved:
            return None, f"Il nome gruppo '{name}' è riservato e non può essere usato."
        session = self.Session()
        try:
            group = Group(name=name)
            session.add(group)
            session.commit()
            return group
        except Exception as e:
            session.rollback()
            return None, str(e)
        finally:
            session.close()

    def get_user(self, user_id):
        session = self.Session()
        try:
            return session.query(User).get(user_id)
        finally:
            session.close()

    def get_group(self, group_id):
        session = self.Session()
        try:
            return session.query(Group).get(group_id)
        finally:
            session.close()

    def list_users(self, search=None):
        session = self.Session()
        try:
            q = session.query(User)
            if search:
                q = q.filter(User.username.like(f"%{search}%"))
            return q.all()
        finally:
            session.close()

    def list_groups(self, search=None):
        session = self.Session()
        try:
            q = session.query(Group)
            if search:
                q = q.filter(Group.name.like(f"%{search}%"))
            return q.all()
        finally:
            session.close()

    def update_user(self, user_id, **kwargs):
        session = self.Session()
        try:
            user = session.query(User).get(user_id)
            for k, v in kwargs.items():
                setattr(user, k, v)
            session.commit()
            return user
        except Exception as e:
            session.rollback()
            return None, str(e)
        finally:
            session.close()

    def update_group(self, group_id, **kwargs):
        session = self.Session()
        try:
            group = session.query(Group).get(group_id)
            for k, v in kwargs.items():
                setattr(group, k, v)
            session.commit()
            return group
        except Exception as e:
            session.rollback()
            return None, str(e)
        finally:
            session.close()


    def delete_user(self, user_id):
        session = self.Session()
        try:
            user = session.query(User).get(user_id)
            if user and user.username.lower() in {'admin', 'administrator', 'root', 'superuser'}:
                return False, f"Non è possibile cancellare l'utente riservato '{user.username}'."
            session.delete(user)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            return False, str(e)
        finally:
            session.close()


    def delete_group(self, group_id):
        session = self.Session()
        try:
            group = session.query(Group).get(group_id)
            if group and group.name.lower() in {'admin', 'admins', 'administrator', 'root', 'superuser'}:
                return False, f"Non è possibile cancellare il gruppo riservato '{group.name}'."
            session.delete(group)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            return False, str(e)
        finally:
            session.close()
