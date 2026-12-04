from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.sql import func
from app.core.database.base import Base

class ResearchReportSourceModel(Base):
    __tablename__ = "research_report_source"
    
    research_report_id = Column(Integer, ForeignKey("research_report.id", ondelete="CASCADE"), nullable=False, primary_key=True)
    research_source_id = Column(Integer, ForeignKey("research_source.id", ondelete="CASCADE"), nullable=False, primary_key=True)