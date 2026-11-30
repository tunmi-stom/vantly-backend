from datetime import datetime
from pydantic import BaseModel, ConfigDict

class ResearchExecutionSchema(BaseModel):
    # Unique execution identifier
    id: int 
    
    # Associated research request 
    research_request_id: int
    
    # Current execution status
    # Possible Values: `PENDING`, `RUNNING`, `CANCELLED`, `FAILED`, `COMPLETED`
    status: str
    
    # Current research stage
    current_stage: str | None = None
    
    # User's selected update interval in seconds
    notification_interval: int | None = None
    
    # Execution creation time
    created_at: datetime
    
    # Execution Begining Time
    started_at: datetime | None = None
    
    # Execution Ending Time
    completed_at: datetime | None = None
    
    # Last Progress Notification Time
    last_progress_update_at: datetime | None = None
    
    # Number of retries
    retry_count: int | None = None
    
    # Reason for Execution Failure
    failure_reason: str | None = None
    
    
class ResearchExecutionResponseSchema(ResearchExecutionSchema):
    model_config = ConfigDict(from_attributes=True)