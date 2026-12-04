from sqlalchemy import Column, Text, String, Integer, DateTime, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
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
    research_plan = relationship("ResearchPlanModel", back_populates="research_request", uselist=False)
    research_report = relationship("ResearchReportModel", back_populates="research_request", uselist=False)
    research_sources = relationship("ResearchSourceModel", back_populates="research_request")
    
class ResearchPlanModel(Base):
    __tablename__ = "research_plan"
    
    __table_args__ = (
        UniqueConstraint(
            "research_request_id",
            name="unique_research_request_id_for_research_plan"
        ),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    research_request_id = Column(Integer, ForeignKey("research_request.id", ondelete="CASCADE"), nullable=False)
    research_objective = Column(Text, nullable=False)
    research_questions = Column(JSONB, nullable=False)
    search_queries = Column(JSONB, nullable=False)
    
    # Relationship(s)
    research_request = relationship("ResearchRequestModel", back_populates="research_plan")
    
class ResearchSourceModel(Base):
    __tablename__ = "research_source"
    
    __table_args__ = (
        CheckConstraint(
            "1 <= source_credibility <= 100",
            name="source_credibilit_constraint"
        ),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    research_request_id = Column(Integer, ForeignKey("research_request.id", ondelete="CASCADE"), nullable=False)
    source_title = Column(String, nullable=False)
    source_url = Column(String, nullable=False)
    source_provider = Column(String, nullable=False)
    source_published_at = Column(DateTime(timezone=True), nullable=True)
    source_ai_summary = Column(Text, nullable=False)
    source_credibility = Column(Integer, nullable=False)
    
    # Relationship(s)
    research_reports = relationship("ResearchReportModel", secondary="research_report_source", back_populates="research_sources")
    research_request = relationship("ResearchRequestModel", back_populates="research_sources")
    
class ResearchReportModel(Base):
    __tablename__ = "research_report"
    
    __table_args__ = (
        CheckConstraint(
            "1 <= report_reliability <= 100",
            name="report_reliability_constraint"
        ),
        UniqueConstraint(
            "research_request_id",
            name="unique_research_request_id_for_research_report"
        )
    )
    
    id = Column(Integer, primary_key=True, index=True)
    research_request_id = Column(Integer, ForeignKey("research_request.id", ondelete="CASCADE"), nullable=False)
    report_title = Column(String, nullable=False)
    report_summary = Column(Text, nullable=False)
    report_findings = Column(JSONB, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    report_reliability = Column(Integer, nullable=False)
    
    research_sources = relationship("ResearchSourceModel", secondary="research_report_source", back_populates="research_reports")
    research_request = relationship("ResearchRequestModel", back_populates="research_report")