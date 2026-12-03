from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
cors = CORS()

# Simple in-memory JWT revocation set for explicit logout within token lifetime.
# For multi-worker production scaling, back this with PostgreSQL or Redis if needed.
revoked_jtis: set[str] = set()
