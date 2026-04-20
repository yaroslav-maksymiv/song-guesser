from app import create_app, db
from app.models import User

app = create_app()

with app.app_context():
    if User.query.filter_by(username="admin").first():
        print("Admin user already exists.")
    else:
        admin = User(username="admin", email="admin@example.com", is_admin=True)
        admin.set_password("admin")
        db.session.add(admin)
        db.session.commit()
        print("Admin user created  →  username: admin  |  password: admin")