from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, time

class UserBase(BaseModel):
    discord_id: str
    username: Optional[str] = None
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None

class UserCreate(UserBase):
    pass

class User(UserBase):
    id: int
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True  

class QuestionBase(BaseModel):
    question_text: str
    order: int = 0

class QuestionCreate(QuestionBase):
    pass

class Question(QuestionBase):
    id: int
    checkin_id: int
    created_at: Optional[datetime]

    class Config:
        from_attributes = True  

class CheckinUser(BaseModel):
    id: int
    user_id: int
    user: User

    class Config:
        from_attributes = True  

class CheckinBase(BaseModel):
    name: str
    channel_id: str
    guild_id: str
    schedule_time: time
    post_time: Optional[time]


class CheckinCreate(CheckinBase):
    users: list[UserBase] = []   


class Checkin(CheckinBase):
    id: int
    users: list[CheckinUser] = []
    questions: list[Question] = []

    class Config:
        from_attributes = True  


class ResponseBase(BaseModel):
    id: int
    checkin_id: int
    user_id: int
    question_id: int
    response_text: str
    response_date: datetime
    guild_id: Optional[str] 

class ResponseCreate(ResponseBase):
    pass

class Response(ResponseBase):
    id: int
    response_date: datetime
    created_at: datetime
    user: User
    question: Question

    class Config:
        from_attributes = True  
