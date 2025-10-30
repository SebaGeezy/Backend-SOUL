from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from typing import List, Optional
from datetime import date, datetime, timedelta
import models, schemas

def crear_venta(db: Session, venta: schemas.VentaCreate):
    db_venta = models.Venta(
        fecha=venta.fecha,
        monto=venta.monto,
        producto=venta.producto,
        descripcion=venta.descripcion
    )
    db.add(db_venta)
    db.commit()
    db.refresh(db_venta)
    return db_venta

def get_ventas(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Venta).offset(skip).limit(limit).all()

def get_venta(db: Session, venta_id: int):
    return db.query(models.Venta).filter(models.Venta.id == venta_id).first()

def delete_venta(db: Session, venta_id: int):
    db_venta = db.query(models.Venta).filter(models.Venta.id == venta_id).first()
    if db_venta:
        db.delete(db_venta)
        db.commit()
    return db_venta

def get_ventas_por_dia(db: Session, fecha_inicio: Optional[date] = None, fecha_fin: Optional[date] = None):
    query = db.query(
        models.Venta.fecha,
        func.sum(models.Venta.monto).label('total_ventas'),
        func.count(models.Venta.id).label('cantidad_ventas')
    ).group_by(models.Venta.fecha)
    
    if fecha_inicio:
        query = query.filter(models.Venta.fecha >= fecha_inicio)
    if fecha_fin:
        query = query.filter(models.Venta.fecha <= fecha_fin)
    
    resultados = query.order_by(models.Venta.fecha).all()

    # Convertimos cada tupla a diccionario para que FastAPI pueda serializar
    return [
        {
            "fecha": str(r[0]),  # convertir date a string
            "total_ventas": float(r[1]),
            "cantidad_ventas": int(r[2])
        }
        for r in resultados
    ]


def get_ventas_por_mes(db: Session, año: Optional[int] = None):
    query = db.query(
        extract('month', models.Venta.fecha).label('mes'),
        extract('year', models.Venta.fecha).label('año'),
        func.sum(models.Venta.monto).label('total_ventas'),
        func.count(models.Venta.id).label('cantidad_ventas')
    ).group_by(
        extract('month', models.Venta.fecha),
        extract('year', models.Venta.fecha)
    )
    
    if año:
        query = query.filter(extract('year', models.Venta.fecha) == año)
    
    resultados = query.order_by(extract('year', models.Venta.fecha), extract('month', models.Venta.fecha)).all()

    return [
        {
            "mes": int(r[0]),
            "año": int(r[1]),
            "total_ventas": float(r[2]),
            "cantidad_ventas": int(r[3])
        }
        for r in resultados
    ]

def get_resumen_estadisticas(db: Session):
    stats = db.query(
        func.sum(models.Venta.monto).label('total_ventas'),
        func.count(models.Venta.id).label('cantidad_ventas'),
        func.avg(models.Venta.monto).label('promedio_venta'),
        func.max(models.Venta.monto).label('venta_maxima'),
        func.min(models.Venta.monto).label('venta_minima')
    ).first()
    
    return {
        "total_ventas": float(stats.total_ventas or 0),
        "cantidad_ventas": int(stats.cantidad_ventas or 0),
        "promedio_venta": float(stats.promedio_venta or 0),
        "venta_maxima": float(stats.venta_maxima or 0),
        "venta_minima": float(stats.venta_minima or 0)
    }

def get_promedio_ventas_diarias(db: Session, fecha_inicio: Optional[date] = None, fecha_fin: Optional[date] = None):
    # Si no se especifican fechas, usar los últimos 30 días
    if not fecha_inicio:
        fecha_inicio = date.today() - timedelta(days=30)
    if not fecha_fin:
        fecha_fin = date.today()
    
    # Obtener ventas por día en el rango especificado
    ventas_por_dia = get_ventas_por_dia(db, fecha_inicio, fecha_fin)
    
    if not ventas_por_dia:
        return {
            "promedio_diario": 0,
            "dias_con_ventas": 0,
            "total_dias": (fecha_fin - fecha_inicio).days + 1
        }
    
    total_ventas = sum(venta.total_ventas for venta in ventas_por_dia)
    dias_con_ventas = len(ventas_por_dia)
    total_dias = (fecha_fin - fecha_inicio).days + 1
    
    promedio_diario = total_ventas / total_dias if total_dias > 0 else 0
    
    return {
        "promedio_diario": round(promedio_diario, 2),
        "dias_con_ventas": dias_con_ventas,
        "total_dias": total_dias
    }


# Funciones CRUD para Excel
def crear_excel_archivo(db: Session, archivo: schemas.ExcelArchivoCreate):
    """Crear un nuevo archivo Excel con sus hojas"""
    db_archivo = models.ExcelArchivo(
        nombre=archivo.nombre,
        oculto=archivo.oculto
    )
    db.add(db_archivo)
    db.flush()  # Para obtener el ID sin hacer commit
    
    # Crear las hojas asociadas
    for hoja_data in archivo.hojas:
        db_hoja = models.ExcelHoja(
            archivo_id=db_archivo.id,
            nombre=hoja_data.nombre,
            datos=hoja_data.datos,
            columnas=hoja_data.columnas
        )
        db.add(db_hoja)
    
    db.commit()
    db.refresh(db_archivo)
    return db_archivo


def obtener_excel_archivos(db: Session, skip: int = 0, limit: int = 100, incluir_ocultos: bool = False):
    """Obtener todos los archivos Excel"""
    query = db.query(models.ExcelArchivo)
    if not incluir_ocultos:
        query = query.filter(models.ExcelArchivo.oculto == False)
    return query.order_by(models.ExcelArchivo.fecha_subida.desc()).offset(skip).limit(limit).all()


def obtener_excel_archivo(db: Session, archivo_id: int):
    """Obtener un archivo Excel por ID"""
    return db.query(models.ExcelArchivo).filter(models.ExcelArchivo.id == archivo_id).first()


def actualizar_excel_archivo(db: Session, archivo_id: int, archivo_update: schemas.ExcelArchivoUpdate):
    """Actualizar un archivo Excel"""
    db_archivo = db.query(models.ExcelArchivo).filter(models.ExcelArchivo.id == archivo_id).first()
    if not db_archivo:
        return None
    
    if archivo_update.nombre is not None:
        db_archivo.nombre = archivo_update.nombre
    if archivo_update.oculto is not None:
        db_archivo.oculto = archivo_update.oculto
    
    # Si se actualizan las hojas, eliminar las antiguas y crear las nuevas
    if archivo_update.hojas is not None:
        # Eliminar hojas existentes
        db.query(models.ExcelHoja).filter(models.ExcelHoja.archivo_id == archivo_id).delete()
        # Crear nuevas hojas
        for hoja_data in archivo_update.hojas:
            db_hoja = models.ExcelHoja(
                archivo_id=archivo_id,
                nombre=hoja_data.nombre,
                datos=hoja_data.datos,
                columnas=hoja_data.columnas
            )
            db.add(db_hoja)
    
    db.commit()
    db.refresh(db_archivo)
    return db_archivo


def eliminar_excel_archivo(db: Session, archivo_id: int):
    """Eliminar un archivo Excel (y sus hojas por cascade)"""
    db_archivo = db.query(models.ExcelArchivo).filter(models.ExcelArchivo.id == archivo_id).first()
    if db_archivo:
        db.delete(db_archivo)
        db.commit()
    return db_archivo


def ocultar_excel_archivo(db: Session, archivo_id: int):
    """Ocultar un archivo Excel"""
    db_archivo = db.query(models.ExcelArchivo).filter(models.ExcelArchivo.id == archivo_id).first()
    if db_archivo:
        db_archivo.oculto = True
        db.commit()
        db.refresh(db_archivo)
    return db_archivo


def mostrar_excel_archivo(db: Session, archivo_id: int):
    """Mostrar un archivo Excel (restaurar desde ocultos)"""
    db_archivo = db.query(models.ExcelArchivo).filter(models.ExcelArchivo.id == archivo_id).first()
    if db_archivo:
        db_archivo.oculto = False
        db.commit()
        db.refresh(db_archivo)
    return db_archivo
