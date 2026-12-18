from enum import Enum
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

class Tier(str, Enum):
    HOT='HOT'; WARM='WARM'; COLD='COLD'
class Status(str, Enum):
    NEW='NEW'; HUMAN_REVIEW='HUMAN_REVIEW'; MEETING_SIMULATED='MEETING_SIMULATED'; FOLLOW_UP_QUEUED='FOLLOW_UP_QUEUED'; NURTURE='NURTURE'; OPTED_OUT='OPTED_OUT'; FAILED='FAILED'
class LeadFields(BaseModel):
    name: Optional[str]=None
    email: Optional[str]=None
    phone: Optional[str]=None
    company: Optional[str]=None
    location: Optional[str]=None
    requirement: Optional[str]=None
    budget: Optional[float]=None
    timeline: Optional[str]=None
    decision_maker: Optional[bool]=None
    additional_information: Optional[str]=None
class Qualification(BaseModel):
    fields: LeadFields
    score: int=Field(ge=0,le=100)
    classification: Tier
    confidence: float=Field(ge=0,le=1)
    explanation: str
    signals: list[str]=[]
    clarifying_questions: list[str]=[]
    sensitive: bool=False
    opt_out: bool=False
class InstagramPayload(BaseModel):
    username: str
    text: str
    message_id: Optional[str]=None
class WebsitePayload(BaseModel):
    name: Optional[str]=None
    email: Optional[str]=None
    phone: Optional[str]=None
    company: Optional[str]=None
    message: str
    form_id: Optional[str]=None
