from sqlalchemy import Column, Text, String, Integer, DateTime, ForeignKey
from sqlalchemy.sql  import func
from sqlalchemy.orm import relationship
from app.core.database.base import Base
from app.utils.enums import Language, ResearchDepth

class ResearchRequestModel(Base):
    __tablename__ = "research_request"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("vantly_users.id", ondelete="CASCADE"), nullable=False)
    original_query = Column(String, nullable=False)
    research_scope = Column(Text, nullable=False)
    research_depth = Column(String, nullable=False, default=ResearchDepth.STANDARD.value)
    research_language = Column(String, nullable=False, default=Language.ENG.value)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship(s)
    user = relationship("User", back_populates="research_requests")
    research_execution = relationship("ResearchExecution", back_populates="research_request", uselist=False)