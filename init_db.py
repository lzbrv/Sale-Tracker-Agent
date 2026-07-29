from models import Base
from agent_tools import engine

Base.metadata.create_all(bind=engine)

print("Database tables created.")