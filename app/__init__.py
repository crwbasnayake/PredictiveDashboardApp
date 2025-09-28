from flask import Flask
import os

def create_app():
    app = Flask(__name__, template_folder='../templates', static_folder='../static')  # Explicitly define the path to templates

    # Register blueprints or routes
    from .routes import main
    app.register_blueprint(main)

    return app
