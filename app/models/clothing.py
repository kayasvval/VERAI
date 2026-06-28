from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from app.db import Base

class Clothing(Base):
    __tablename__ = "clothes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    category = Column(String) # top, bottom, etc.
    color = Column(String, nullable=True)
    fabric = Column(String, nullable=True)
    style_tags = Column(JSON, nullable=True) # AI detected tags
    image_url = Column(String)
    is_favorite = Column(Boolean, default=False)
    
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    owner = relationship("User", back_populates="clothes")
