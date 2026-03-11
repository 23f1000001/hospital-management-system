from flask_sqlalchemy import SQLAlchemy
from flask_caching import Cache
from flask_security import Security
from flask_login import LoginManager
from flask_principal import Principal

db = SQLAlchemy()
cache = Cache()
security = Security()
login_manager = LoginManager()
principals = Principal()
