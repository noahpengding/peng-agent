import threading
from datetime import datetime

from sqlalchemy import (
    TIMESTAMP,
    Column,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.dialects.mysql import VARCHAR
from sqlalchemy.ext.declarative import declarative_base
lazy from sqlalchemy.orm import sessionmaker

from config.config import config

Base = declarative_base()





class Chat(Base):
    __tablename__ = "chat"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_name = Column(String(64))
    type = Column(String(64))
    base_model = Column(Text)
    human_input = Column(
        VARCHAR(config.input_max_length, charset='utf8mb4', collation='utf8mb4_unicode_ci'),
        nullable=False
    )
    knowledge_base = Column(Text)
    feedback = Column(String(16), nullable=False, default="no_response")
    created_at = Column(TIMESTAMP, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "user_name": self.user_name,
            "type": self.type,
            "base_model": self.base_model,
            "knowledge_base": self.knowledge_base,
            "human_input": self.human_input,
            "feedback": self.feedback,
            "created_at": self.created_at,
        }
    
class AIResponse(Base):
    __tablename__ = "ai_response"

    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_id = Column(Integer, ForeignKey("chat.id"))
    ai_response = Column(Text)
    created_at = Column(TIMESTAMP, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "chat_id": self.chat_id,
            "ai_response": self.ai_response,
            "created_at": self.created_at,
        }

class AIReasooning(Base):
    __tablename__ = "ai_reasoning"

    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_id = Column(Integer, ForeignKey("chat.id"))
    reasoning_process = Column(Text)
    created_at = Column(TIMESTAMP, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "chat_id": self.chat_id,
            "reasoning_process": self.reasoning_process,
            "created_at": self.created_at,
        }
    
class UserInput(Base):
    __tablename__ = "user_input"

    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_id = Column(Integer, ForeignKey("chat.id"))
    input_type = Column(String(64))
    input_content = Column(Text)
    input_location = Column(Text)
    created_at = Column(TIMESTAMP, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "chat_id": self.chat_id,
            "input_type": self.input_type,
            "input_content": self.input_content,
            "input_location": self.input_location,
            "created_at": self.created_at,
        }

class ToolCall(Base):
    __tablename__ = "tool_call"

    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_id = Column(Integer, ForeignKey("chat.id"))
    call_id = Column(String(128))
    tools_name = Column(String(128))
    tools_argument = Column(Text)
    problem = Column(Text)
    created_at = Column(TIMESTAMP, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "chat_id": self.chat_id,
            "call_id": self.call_id,
            "tools_name": self.tools_name,
            "tools_argument": self.tools_argument,
            "problem": self.problem,
            "created_at": self.created_at,
        }
    
class ToolOutput(Base):
    __tablename__ = "tool_output"

    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_id = Column(Integer, ForeignKey("chat.id"))
    call_id = Column(String(128))
    output_content = Column(Text)
    created_at = Column(TIMESTAMP, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "call_id": self.call_id,
            "output_content": self.output_content,
            "created_at": self.created_at,
        }


class KnowledgeBase(Base):
    __tablename__ = "knowledge_base"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_name = Column(String(64))
    knowledge_base = Column(Text)
    title = Column(Text)
    type = Column(Text)
    path = Column(Text)
    source = Column(Text)
    created_by = Column(Text)
    created_at = Column(TIMESTAMP, default=datetime.now)
    modified_at = Column(TIMESTAMP, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "user_name": self.user_name,
            "knowledge_base": self.knowledge_base,
            "title": self.title,
            "type": self.type,
            "path": self.path,
            "source": self.source,
            "created_by": self.created_by,
            "created_at": self.created_at,
            "modified_at": self.modified_at,
        }


class User(Base):
    __tablename__ = "user"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_name = Column(String(64), unique=True, nullable=False)
    password = Column(String(64), nullable=False)
    email = Column(String(64))
    api_token = Column(String(256))
    default_base_model = Column(Text, default=config.default_base_model)
    default_output_model = Column(Text, default=config.default_base_model)
    default_embedding_model = Column(Text, default=config.embedding_model)
    s3_access_key = Column(String(256), nullable=True)
    s3_secret_key = Column(String(256), nullable=True)
    system_prompt = Column(Text, nullable=True)
    long_term_memory = Column(Text, nullable=True, default="[]")
    created_at = Column(TIMESTAMP, default=datetime.now)
    modified_at = Column(TIMESTAMP, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "user_name": self.user_name,
            "password": self.password,
            "email": self.email,
            "api_token": self.api_token,
            "default_base_model": self.default_base_model,
            "default_output_model": self.default_output_model,
            "default_embedding_model": self.default_embedding_model,
            "s3_access_key": self.s3_access_key,
            "s3_secret_key": self.s3_secret_key,
            "system_prompt": self.system_prompt,
            "long_term_memory": self.long_term_memory,
            "created_at": self.created_at,
            "modified_at": self.modified_at,
        }

# Database engine and session configuration
def get_database_url():
    return f"mysql+mysqlconnector://{config.mysql_user}:{config.mysql_password}@{config.mysql_host}/{config.mysql_database}"


_engine = None
_session_maker = None
_lock = threading.RLock()


def create_db_engine():
    global _engine
    if _engine is None:
        with _lock:
            if _engine is None:
                _engine = create_engine(
                    get_database_url(),
                    pool_pre_ping=True,
                    pool_recycle=3600,
                    echo=False,
                )
    return _engine


def get_session_maker():
    global _session_maker
    if _session_maker is None:
        with _lock:
            if _session_maker is None:
                engine = create_db_engine()
                _session_maker = sessionmaker(bind=engine)
    return _session_maker
