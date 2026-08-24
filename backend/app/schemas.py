from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field
class SessionCreate(BaseModel): provider:Literal["ollama","anthropic"]="ollama"; user_metadata:dict=Field(default_factory=dict)
class SessionOut(BaseModel): session_id:UUID; provider:str
class MessageIn(BaseModel): message:str=Field(min_length=2,max_length=8000); provider:Literal["ollama","anthropic"]|None=None
class SourceOut(BaseModel): episode_title:str; guest:str; source_url:str; snippet:str; chunk_id:str
class MessageOut(BaseModel): reply:str; sources:list[SourceOut]; provider_used:str
class ArtifactIn(BaseModel): session_id:UUID; format:Literal["markdown","html"]="markdown"; instructions:str=Field(max_length=2000); provider:Literal["ollama","anthropic"]|None=None
class ArtifactOut(BaseModel): content:str; format:str; provider_used:str; sanitized:bool
