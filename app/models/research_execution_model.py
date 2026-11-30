from sqlalchemy import Column, String, Text, DateTime, Integer, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database.base import Base
from app.utils.enums import ExecutionStatus, ExecutionCurrentStage

class ResearchExecution(Base):
    __tablename__ = "research_execution_data"
    id = Column(Integer, primary_key=True, index=True)
    research_request_id = Column(
        Integer, 
        ForeignKey("research_request.id", ondelete="CASCADE"), 
        unique=True,
        nullable=False
    )
    status = Column(String, nullable=False, default=ExecutionStatus.PENDING.value)
    current_stage = Column(String, nullable=True, default=None)
    notification_interval = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    last_progress_update_at = Column(DateTime(timezone=True), nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    failure_reason = Column(Text, nullable=True)
    
    # Relationship(s)
    research_request = relationship("ResearchRequestModel", back_populates="research_execution")