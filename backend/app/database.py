"""
Database connection setup using SQLAlchemy.

This module defines the SQLAlchemy engine, session factory, and base class.
The default `DATABASE_URL` points to a MySQL database using the PyMySQL
driver. You can override it by setting the `DATABASE_URL` environment
variable, e.g. `mysql+pymysql://user:password@localhost:3306/foodloop`.

"""

import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Read the database URL from an environment variable or use a sensible default.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://foodloop_user:foodloop_password@localhost:3306/foodloop",
)

# Create the SQLAlchemy engine. SQLAlchemy will use the PyMySQL driver
# automatically when the URI starts with ``mysql+pymysql``.
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

# Configure a session factory. autocommit=False and autoflush=False are
# recommended settings when using FastAPI to avoid surprising behaviour.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models. All SQLAlchemy models should inherit from this.
Base = declarative_base()