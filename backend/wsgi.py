"""WSGI entry point for Gunicorn (Render/Linux) and Waitress."""
from app import create_app

app = create_app()
