import uuid
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase): pass
class Session(Base):
    __tablename__="sessions"; id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc)); metadata_json:Mapped[dict]=mapped_column("metadata",JSONB,default=dict); messages:Mapped[list["Message"]]=relationship(cascade="all, delete-orphan")
class Message(Base):
    __tablename__="messages"; id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4); session_id:Mapped[uuid.UUID]=mapped_column(ForeignKey("sessions.id",ondelete="CASCADE"),index=True); role:Mapped[str]=mapped_column(String(16)); content:Mapped[str]=mapped_column(Text); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc)); sources:Mapped[list]=mapped_column(JSONB,default=list); provider_used:Mapped[str|None]=mapped_column(String(80),nullable=True)
class TranscriptChunk(Base):
    __tablename__="transcript_chunks"; id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4); episode_slug:Mapped[str]=mapped_column(String(180),index=True); episode_title:Mapped[str]=mapped_column(Text); guest:Mapped[str]=mapped_column(String(180)); source_url:Mapped[str]=mapped_column(Text); chunk_index:Mapped[int]; chunk_text:Mapped[str]=mapped_column(Text); embedding:Mapped[list]=mapped_column(JSONB,default=list)
