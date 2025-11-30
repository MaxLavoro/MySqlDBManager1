
# mysql_db_manager

>Libreria Python riutilizzabile per la gestione di database MySQL remoti con SQLAlchemy, gestione utenti/gruppi, permessi granulari per riga e CRUD trasparente.

## Funzionalità principali

- Gestione utenti e gruppi (relazione molti-a-molti)
- CRUD dedicati per utenti e gruppi
- Blocco su nomi riservati: non è possibile creare o eliminare utenti/gruppi con nomi come 'admin', 'admins', 'administrator', 'root', 'superuser'
- Sistema di permessi granulari per riga (read, write, ecc.) con funzioni dedicate:
	- grant: assegna permessi
	- revoke: revoca permessi
	- update_permission: modifica tipo di permesso
	- check: verifica permessi
- Soft delete e ownership sulle righe
- Interfaccia ORM generica per tabelle custom
- Sessione SQLAlchemy con filtri trasparenti su permessi e soft delete
- Import centralizzato tramite `MySQLDBManager`
- Pronta per estensione e utilizzo in altri progetti

## Installazione

```bash
pip install sqlalchemy pymysql
```

## Configurazione
Modifica `mysql_db_manager/config.py` con i dati del tuo database MySQL.

## Utilizzo base

### 1. Connessione e setup
```python
from mysql_db_manager import MySQLDBManager
db = MySQLDBManager()
```


### 2. Gestione utenti e gruppi
```python
# Aggiungi un gruppo (nomi riservati come 'admin', 'admins', ecc. sono bloccati)
group, err = db.add_group('admin')  # err contiene il messaggio se il nome è riservato
# Aggiungi un utente e assegnalo a uno o più gruppi
user, err = db.add_user('testuser', 'test@example.com', group_names=['admin'])
# Lista utenti
users = db.list_users()
# Aggiorna utente
user2, err = db.update_user(user.id, email='new@example.com')
# Cancella utente (non è possibile cancellare utenti riservati)
ok, err = db.delete_user(user.id)
```
## Note di sicurezza

- Non è possibile creare o eliminare utenti/gruppi con nomi riservati ('admin', 'admins', 'administrator', 'root', 'superuser').
- La cancellazione di questi utenti/gruppi restituisce un errore e non viene eseguita.

### 3. Permessi granulari per riga
```python
from mysql_db_manager import RowPermission
session = db.Session()
# Concedi permesso di lettura a un utente su una riga
perm = RowPermission(
	table_name='mytable', row_id=1, user_id=42, permission_type='read', granted_by=1
)
session.add(perm)
session.commit()
# Recupera tutti i permessi di un utente
perms = RowPermission.get_permissions_for_user(session, user_id=42)
```

### 4. Soft delete e ownership
```python
from mysql_db_manager import ProtectedRowMixin
# Definisci un modello custom che eredita da ProtectedRowMixin
class MyModel(ProtectedRowMixin, db.Base):
	__tablename__ = 'mytable'
	id = db.Table.c.id  # oppure Column(Integer, primary_key=True)
	# ... altri campi ...
# Soft delete
obj = session.query(MyModel).first()
obj.soft_delete(user_id=1)
session.commit()
```

### 5. ORM generico per tabelle custom
```python
# Recupera una tabella esistente
table = db.orm.get_table('mytable')
# Query diretta
with db.orm.get_session() as session:
	rows = session.query(table).all()
```

### 6. Sessione con permessi trasparenti
```python
from mysql_db_manager import PermissionedSession
session = PermissionedSession(bind=db.engine, user_id=42, user_groups=[1,2])
# Le query su modelli con ProtectedRowMixin filtrano automaticamente per permessi e soft delete
objs = session.query(MyModel).all()
```

## Test
Vedi la cartella `tests/` per test CRUD su utenti e gruppi.

## Estendibilità
Puoi aggiungere facilmente nuovi modelli, permessi custom e logica di business sfruttando i mixin e la sessione custom.
