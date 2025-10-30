from fastapi import FastAPI, HTTPException, Depends
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import asyncio
import models, schemas, crud
from database import SessionLocal, engine

# Crear las tablas en la base de datos
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Panel de Seguimiento de Ventas", version="1.0.0")

origins = [
    "http://localhost:4200",
    "http://127.0.0.1:4200"
]

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar dominios específicos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency para obtener la sesión de la base de datos
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Endpoints ---
@app.get("/")
async def root():
    return {"message": "Panel de Seguimiento de Ventas API"}

@app.get("/health")
def health_check():
    """
    Health check para Docker.
    Retorna status ok si la API está funcionando.
    """
    return {"status": "ok"}

# Endpoints para ventas
@app.post("/ventas/", response_model=schemas.Venta)
def crear_venta(venta: schemas.VentaCreate, db: Session = Depends(get_db)):
    return crud.crear_venta(db=db, venta=venta)

@app.get("/ventas/", response_model=List[schemas.Venta])
def leer_ventas(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    ventas = crud.get_ventas(db, skip=skip, limit=limit)
    return ventas

@app.get("/ventas/{venta_id}", response_model=schemas.Venta)
def leer_venta(venta_id: int, db: Session = Depends(get_db)):
    db_venta = crud.get_venta(db, venta_id=venta_id)
    if db_venta is None:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    return db_venta

@app.delete("/ventas/{venta_id}")
def eliminar_venta(venta_id: int, db: Session = Depends(get_db)):
    db_venta = crud.get_venta(db, venta_id=venta_id)
    if db_venta is None:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    crud.delete_venta(db, venta_id=venta_id)
    return {"message": "Venta eliminada exitosamente"}

# Endpoints para estadísticas
@app.get("/estadisticas/ventas-por-dia")
def ventas_por_dia(fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None, db: Session = Depends(get_db)):
    if fecha_inicio:
        fecha_inicio = datetime.strptime(fecha_inicio, "%Y-%m-%d").date()
    if fecha_fin:
        fecha_fin = datetime.strptime(fecha_fin, "%Y-%m-%d").date()
    return crud.get_ventas_por_dia(db, fecha_inicio, fecha_fin)

@app.get("/estadisticas/ventas-por-mes")
def ventas_por_mes(año: Optional[int] = None, db: Session = Depends(get_db)):
    return crud.get_ventas_por_mes(db, año)

@app.get("/estadisticas/resumen")
def resumen_estadisticas(db: Session = Depends(get_db)):
    return crud.get_resumen_estadisticas(db)

@app.get("/estadisticas/promedio-diario")
def promedio_ventas_diarias(fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None, db: Session = Depends(get_db)):
    if fecha_inicio:
        fecha_inicio = datetime.strptime(fecha_inicio, "%Y-%m-%d").date()
    if fecha_fin:
        fecha_fin = datetime.strptime(fecha_fin, "%Y-%m-%d").date()
    return crud.get_promedio_ventas_diarias(db, fecha_inicio, fecha_fin)

# Endpoints para Excel
@app.post("/excel/archivos", response_model=schemas.ExcelArchivo)
def crear_excel_archivo_endpoint(archivo: schemas.ExcelArchivoCreate, db: Session = Depends(get_db)):
    """Crear un nuevo archivo Excel"""
    return crud.crear_excel_archivo(db=db, archivo=archivo)

@app.get("/excel/archivos", response_model=List[schemas.ExcelArchivo])
def leer_excel_archivos(skip: int = 0, limit: int = 100, incluir_ocultos: bool = False, db: Session = Depends(get_db)):
    """Obtener todos los archivos Excel"""
    return crud.obtener_excel_archivos(db, skip=skip, limit=limit, incluir_ocultos=incluir_ocultos)

@app.get("/excel/archivos/{archivo_id}", response_model=schemas.ExcelArchivo)
def leer_excel_archivo(archivo_id: int, db: Session = Depends(get_db)):
    """Obtener un archivo Excel por ID"""
    db_archivo = crud.obtener_excel_archivo(db, archivo_id=archivo_id)
    if db_archivo is None:
        raise HTTPException(status_code=404, detail="Archivo Excel no encontrado")
    return db_archivo

# --- WebSocket para progreso de carga de Excel ---
@app.websocket("/ws/excel/progreso")
async def websocket_excel_progreso(websocket: WebSocket):
    # Aceptar la conexión
    await websocket.accept()
    try:
        # Emitir progreso simulado 0..100 para alimentar la barra del front
        for i in range(0, 101, 5):
            await websocket.send_json({"progress": i})
            await asyncio.sleep(0.1)
        # Mantener una pequeña notificación final
        await websocket.send_json({"progress": 100})
        await websocket.close()
    except WebSocketDisconnect:
        # Cliente se desconectó, no es error
        pass

@app.put("/excel/archivos/{archivo_id}", response_model=schemas.ExcelArchivo)
def actualizar_excel_archivo_endpoint(archivo_id: int, archivo_update: schemas.ExcelArchivoUpdate, db: Session = Depends(get_db)):
    """Actualizar un archivo Excel"""
    db_archivo = crud.actualizar_excel_archivo(db, archivo_id=archivo_id, archivo_update=archivo_update)
    if db_archivo is None:
        raise HTTPException(status_code=404, detail="Archivo Excel no encontrado")
    return db_archivo

@app.delete("/excel/archivos/{archivo_id}")
def eliminar_excel_archivo_endpoint(archivo_id: int, db: Session = Depends(get_db)):
    """Eliminar un archivo Excel permanentemente"""
    db_archivo = crud.eliminar_excel_archivo(db, archivo_id=archivo_id)
    if db_archivo is None:
        raise HTTPException(status_code=404, detail="Archivo Excel no encontrado")
    return {"message": "Archivo Excel eliminado exitosamente"}

@app.patch("/excel/archivos/{archivo_id}/ocultar", response_model=schemas.ExcelArchivo)
def ocultar_excel_archivo_endpoint(archivo_id: int, db: Session = Depends(get_db)):
    """Ocultar un archivo Excel"""
    db_archivo = crud.ocultar_excel_archivo(db, archivo_id=archivo_id)
    if db_archivo is None:
        raise HTTPException(status_code=404, detail="Archivo Excel no encontrado")
    return db_archivo

@app.patch("/excel/archivos/{archivo_id}/mostrar", response_model=schemas.ExcelArchivo)
def mostrar_excel_archivo_endpoint(archivo_id: int, db: Session = Depends(get_db)):
    """Mostrar un archivo Excel (restaurar desde ocultos)"""
    db_archivo = crud.mostrar_excel_archivo(db, archivo_id=archivo_id)
    if db_archivo is None:
        raise HTTPException(status_code=404, detail="Archivo Excel no encontrado")
    return db_archivo

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)