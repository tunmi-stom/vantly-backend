from datetime import datetime
from typing import Dict, List, Any
from pydantic import BaseModel

class ResearchRequestSchema(BaseModel):
    id: int 
    # Research Request Parameter:  `ORIGINAL QUERY`
    # This represents the original question that was passed into the Research
    original_query: str 
    
    # Research Request Parameter:  `RESEARCH SCOPE`
    # This represents how wide the research will be, considering boundaries
    # so that the Research is too ambiguous. 
    # It will be determined by an LLM.
    research_scope: str 
    
    # Research Request Parameter: `RESEARCH DEPTH`
    # This represents the depth or level of investigation Vantly conducts.
    # It will be set according to the subscription of the user.
    research_depth: str
    
    # Research Request Parameter: `RESEARCH LANGUAGE`
    # This represents the current language of the research.
    # It will be determined by the current settings of the User (User Preference). 
    research_language: str
    
    # Research Request Parameter: `DURATION OF MONITORING`
    # To be decided later. Not included in the current MVP.
    # duration_of_monitoring: int
    
    
class ResearchPlanSchema(BaseModel):
    id: int 
    
    # Research Plan Parameter: `RESEARCH REQUEST ID`
    # This represents the Research request id that 
    # was used to create this research plan.
    # DETERMINED BY VANTLY
    research_request_id: int

    # Research Plan Parameter: `RESEARCH OBJECTIVE`
    # This is the detailed description of what the 
    # research is going to accomplish.
    # DETERMINED BY AI and VANTLY
    research_objective: str
    
    # Research Plan Parameter: `RESEARCH QUESTIONS`
    # This breaks the current search query into 
    # smaller units of simplified questions that needs
    # to be answered based on the complexity of the query.
    # DETERMINED BY AI
    research_questions: List[str]
    
    # Research Plan Parameter: `SEARCH QUERIES`
    # This represents the various Searches that Vantly will use against
    # external sources.
    # DETERMINED BY AI
    search_queries: List[str]
    
class ResearchSourceSchema(BaseModel):
    id: int
    
    # Research Source Parameter: `RESEARCH REQUEST ID`
    # This associates a source to its research identity,
    # i.e the request that generated it.
    research_request_id: int
    
    # Research Source Parameter: `TITLE`
    # Title of the source.
    source_title: str
    
    # Research Source Parameter: `URL`
    # Original source reference.
    source_url: str
    
    # Research Source Parameter: `PROVIDER`
    # This represents the external provider that supplied this response.
    source_provider: str
    
    # Research Source Parameter: `PUBLISHED AT`
    # If available, the publication date
    source_published_at: datetime | None = None
    
    # Research Source Parameter: `AI SUMMARY`
    # AI generated summary for the information.
    source_ai_summary: str
    
    # Research Source Parameter: `CREDIBILITY`
    # Represents the credibility score of the information.
    source_credibility: int
    
class ResearchReportSchema(BaseModel):
    id: int
    
    # Research Report Parameter: `RESEARCH REQUEST ID`
    # Identifies the research request
    research_request_id: int 
    
    # Research Report Parameter: `REPORT TITLE`
    # Title of the report given
    report_title: str
    
    # Research Report Parameter: `REPORT SUMMARY`
    # Detailed Overview of the research
    report_summary: str
    
    # Research Report Parameter: `REPORT FINDINGS`
    # Detailed Findings on a Research Request
    report_findings: List[str] | List[Dict[str, Any]]
    
    # Research Report Parameter: `REPORT SOURCES`
    # List of sources IDs that supplied the information.
    report_sources: List[int]
    
    # Research Report Parameter: `CREATED AT`
    # Time in UTC+1 the report was created.
    created_at: datetime
    
    # Research Report Parameter: `REPORT RELIABILITY`
    # The average of the total credibility scores in
    # the Research Source
    report_reliability: int