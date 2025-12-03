from flask import Flask
from config.env import Config
from config.database import init_db
from flask_jwt_extended import JWTManager
from flask_smorest import Api
from flask_cors import CORS
from routes.user import user_routes
from routes.plan import plan_routes
from routes.subscription import subscription_routes
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()


def create_app(test_config=None):
    app = Flask(__name__)

    CORS(app)

    if test_config:
        app.config.update(test_config)
    else:
        app.config.from_object(Config)

    api = Api(app)

    # Initialize database
    init_db(app)

    # Initialize extensions
    JWTManager(app)

    # Register blueprints
    api.register_blueprint(user_routes, url_prefix="/user")
    #api.register_blueprint(customer_routes, url_prefix="/customer")
    api.register_blueprint(plan_routes, url_prefix="/plan")
    api.register_blueprint(subscription_routes, url_prefix="/subscription")

    return app
