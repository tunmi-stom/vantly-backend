from enum import Enum

class Subs(str, Enum):
    FREE = "Free"
    PRO = "Pro"
    PREMIUM = "Premium"
    
class RsdOps(str, Enum):
    CONCISE = "concise"
    STANDARD = "standard"
    DETAILED = "detailed"
    
class EnableNotification(Enum):
    YES = True
    NO = False
    
class Language(str, Enum):
    # English
    ENG = "en"
    
class ResearchDepth(str, Enum):
    SHALLOW = "shallow"
    STANDARD = "standard"
    DEEP = "deep"
    
class ExecutionStatus(str, Enum):
    PENDING = "pending"
    WAITING = "waiting"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    
class ExecutionCurrentStage(str, Enum):
    PLANNING = "planning"
    SOURCE_DISCOVERY = "source_discovery"
    EVIDENCE_ANALYSIS = "evidence_analysis"
    INSIGHT_SYNTHESIS = "insight_synthesis"
    REPORT_GENERATION = "report_generation"
    