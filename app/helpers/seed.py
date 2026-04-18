from ..extensions import db
from ..models.user import User


def seed_defaults():
    """Create default admin + staff accounts on first run."""
    seeds = [
        dict(role='admin',   full_name='System Administrator',
             email='admin@muni.ac.ug',   phone='+256700000000',
             password='Admin@1234',      department=None,      position=None),
        dict(role='staff',   full_name='Sarah Kemigisha',
             email='library@muni.ac.ug', phone='+256700000001',
             password='Library@123',     department='library', position='Librarian'),
        dict(role='staff',   full_name='John Tumwine',
             email='finance@muni.ac.ug', phone='+256700000002',
             password='Finance@123',     department='finance', position='Finance Officer'),
        dict(role='staff',   full_name='Dr. Grace Acen',
             email='faculty@muni.ac.ug', phone='+256700000003',
             password='Faculty@123',     department='faculty', position='Department Secretary'),
    ]
    for s in seeds:
        if not User.query.filter_by(email=s['email']).first():
            u = User(
                role=s['role'], full_name=s['full_name'],
                email=s['email'], phone=s['phone'],
                department=s['department'], position=s['position'],
            )
            u.set_password(s['password'])
            db.session.add(u)
    db.session.commit()
