import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config.database import db # Assuming this is your SQLAlchemy object
from models import User, Plan, Subscription

# Use an in-memory SQLite database for fast, isolated tests
#TEST_DATABASE_URL = "sqlite:///:memory:"
TEST_DATABASE_URL = "mysql+pymysql://root:root@db/subscriptions_wip"

@pytest.fixture(scope="session")
def engine():
    """Initializes the database engine."""
    return create_engine(TEST_DATABASE_URL)

@pytest.fixture(scope="session")
def tables(engine):
    """Creates all database tables."""
    # Bind the models' metadata to the engine
    db.Model.metadata.create_all(engine)
    yield
    db.Model.metadata.drop_all(engine) # Optional: tear down tables after all tests

@pytest.fixture
def session(engine, tables):
    """Provides a fresh database session for each test, isolated by a transaction."""
    connection = engine.connect()
    # Begin a non-autocommit transaction
    transaction = connection.begin()
    
    # Bind the database object's session to this connection/transaction
    db.session = sessionmaker(bind=connection)()
    db.session.begin() # Start an outer transaction managed by the test fixture
    
    yield db.session

    # Rollback the transaction to clean up changes made during the test
    db.session.rollback()
    db.session.close()
    transaction.rollback() # Rollback the outer transaction
    connection.close()