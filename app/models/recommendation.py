from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db import Base

class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    
    weather_info = Column(String) # e.g. "22°C, Sunny"
    style_preference = Column(String)
    
    content = Column(String) # The AI's suggested outfit text
    suggested_item_ids = Column(JSON) # List of clothing IDs used
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="recommendations")
