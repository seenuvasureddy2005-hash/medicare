"""Shared pytest fixtures using an isolated test database."""

from datetime import date, timedelta
import pytest

from app import create_app
from models import db
from services.seed_service import seed_demo_data


@pytest.fixture()
def app():
    test_app = create_app("testing")
    with test_app.app_context():
        db.create_all()
        seed_demo_data()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def login_as(client, email: str, password: str):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )


@pytest.fixture()
def next_weekday():
    d = date.today() + timedelta(days=7)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d
