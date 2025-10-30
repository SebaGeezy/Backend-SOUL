from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional, List

class VentaBase(BaseModel):
    fecha: date
    monto: float
    producto: str
    descripcion: Optional[str] = None

class VentaCreate(VentaBase):
    pass

class Venta(VentaBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class VentaPorDia(BaseModel):
    fecha: date
    total_ventas: float
    cantidad_ventas: int

class VentaPorMes(BaseModel):
    mes: int
    año: int
    total_ventas: float
    cantidad_ventas: int

class ResumenEstadisticas(BaseModel):
    total_ventas: float
    cantidad_ventas: int
    promedio_venta: float
    venta_maxima: float
    venta_minima: float

class PromedioDiario(BaseModel):
    promedio_diario: float
    dias_con_ventas: int
    total_dias: int


# Schemas para Excel
class ExcelHojaBase(BaseModel):
    nombre: str
    datos: List
    columnas: Optional[List] = None


class ExcelHojaCreate(ExcelHojaBase):
    pass


class ExcelHoja(ExcelHojaBase):
    id: int
    archivo_id: int
    created_at: datetime
    updated_at: datetime = None

    class Config:
        from_attributes = True


class ExcelArchivoBase(BaseModel):
    nombre: str
    oculto: bool = False


class ExcelArchivoCreate(ExcelArchivoBase):
    hojas: List[ExcelHojaCreate] = []


class ExcelArchivoUpdate(BaseModel):
    nombre: str = None
    oculto: bool = None
    hojas: Optional[List[ExcelHojaCreate]] = None


class ExcelArchivo(ExcelArchivoBase):
    id: int
    fecha_subida: datetime
    hojas: List[ExcelHoja] = []
    created_at: datetime
    updated_at: datetime = None

    class Config:
        from_attributes = True
