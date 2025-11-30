
from mysql_db_manager.mysql_db_manager import MySQLDBManager

def test_user_group_crud():
    db = MySQLDBManager()
    # Add group
    group = db.add_group('admin')
    assert group is not None
    # Add user
    user = db.add_user('testuser', 'test@example.com', group_names=['admin'])
    assert user is not None
    # List users
    users = db.list_users()
    assert any(u.username == 'testuser' for u in users)
    # Update user
    user2, err = db.update_user(user.id, email='new@example.com')
    assert user2 is not None
    # Delete user
    ok = db.delete_user(user.id)
    assert ok
    # Delete group
    ok = db.delete_group(group.id)
    assert ok
