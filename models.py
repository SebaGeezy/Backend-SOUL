from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

class Venta(Base):
    __tablename__ = "ventas"

    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(Date, nullable=False, index=True)
    monto = Column(Float, nullable=False)
    producto = Column(String(255), nullable=False)
    descripcion = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class ExcelArchivo(Base):
    __tablename__ = "excel_archivos"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(255), nullable=False)
    fecha_subida = Column(DateTime(timezone=True), server_default=func.now())
    oculto = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relación con las hojas
    hojas = relationship("ExcelHoja", back_populates="archivo", cascade="all, delete-orphan")


class ExcelHoja(Base):
    __tablename__ = "excel_hojas"

    id = Column(Integer, primary_key=True, index=True)
    archivo_id = Column(Integer, ForeignKey("excel_archivos.id"), nullable=False)
    nombre = Column(String(255), nullable=False)
    datos = Column(JSON, nullable=False)  # Almacena los datos como JSON
    columnas = Column(JSON, nullable=True)  # Almacena los nombres de columnas como JSON
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relación con el archivo
    archivo = relationship("ExcelArchivo", back_populates="hojas")
