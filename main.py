import os
from datetime import datetime, timezone
from secrets import compare_digest
from bson import ObjectId

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

app = FastAPI()
cliente = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=5000)
base = cliente[os.environ["MONGO_DB"]]
calificaciones = base["calificaciones_pasajeros"]
clave_api = os.environ["WHEELS_API_KEY"]


class Calificacion(BaseModel):
    id_viaje: str = Field(min_length=1)
    id_conductor: str = Field(min_length=1)
    id_pasajero: str = Field(min_length=1)
    calificacion: int = Field(strict=True, ge=1, le=5)
    comentario: str | None = None


def verificar_clave(clave_recibida: str):
    if not compare_digest(clave_recibida.encode(), clave_api.encode()):
        raise HTTPException(401, "Acceso no autorizado")


@app.get("/salud")
def comprobar_conexion(x_api_key: str = Header(default="")):
    verificar_clave(x_api_key)
    try:
        calificaciones.find_one({}, {"_id": 1})
    except PyMongoError:
        raise HTTPException(503, "No se pudo consultar MongoDB")
    return {"mongo": "conectado"}


@app.post("/calificaciones-pasajeros", status_code=201)
def guardar_calificacion(
    datos: Calificacion, x_api_key: str = Header(default="")
):
    verificar_clave(x_api_key)

    documento = {
        "id_viaje": datos.id_viaje,
        "id_conductor": datos.id_conductor,
        "id_pasajero": datos.id_pasajero,
        "calificacion": datos.calificacion,
        "fecha_creacion": datetime.now(timezone.utc),
    }

    comentario = (datos.comentario or "").strip()
    if comentario:
        documento["comentario"] = comentario

    try:
        calificaciones.insert_one(documento)
    except DuplicateKeyError:
        raise HTTPException(409, "Ya calificaste a ese pasajero en este viaje")
    except PyMongoError:
        raise HTTPException(503, "No se pudo guardar en MongoDB")

    return {"mensaje": "Calificación guardada"}


@app.get("/calificaciones-pasajeros/{id_pasajero}")
def consultar_calificaciones(
    id_pasajero: str, x_api_key: str = Header(default="")
):
    verificar_clave(x_api_key)

    try:
        documentos = list(
            calificaciones.find(
                {"id_pasajero": id_pasajero},
                {"_id": 0, "calificacion": 1, "comentario": 1, "fecha_creacion": 1},
            ).sort("fecha_creacion", -1)
        )
    except PyMongoError:
        raise HTTPException(503, "No se pudieron consultar las calificaciones")

    return {"calificaciones": documentos}

class RespuestaOficial(BaseModel):
    id_conductor: str = Field(min_length=1)
    texto: str


@app.put("/rf7/resenias/{id_resenia}/respuesta")
def guardar_respuesta_oficial(
    id_resenia: str,
    datos: RespuestaOficial,
    x_api_key: str = Header(default=""),
):
    verificar_clave(x_api_key)

    if not ObjectId.is_valid(id_resenia):
        raise HTTPException(422, "ID de reseña inválido")

    texto = datos.texto.strip()
    if not texto:
        raise HTTPException(422, "Escribe una respuesta")

    try:
        resultado = base["resenias"].update_one(
            {
                "_id": ObjectId(id_resenia),
                "id_conductor": datos.id_conductor,
                "estado": "PUBLICADA",
            },
            {"$set": {"respuesta.texto": texto}},
        )
    except PyMongoError:
        raise HTTPException(503, "No se pudo guardar la respuesta")

    if resultado.matched_count == 0:
        raise HTTPException(404, "No se encontró la reseña publicada de este conductor")

    return {"mensaje": "Respuesta guardada"}

@app.get("/rf7/conductores/{id_conductor}/resenias")
def listar_resenias_recibidas(
    id_conductor: str,
    x_api_key: str = Header(default=""),
):
    verificar_clave(x_api_key)

    try:
        documentos = base["resenias"].find(
            {"id_conductor": id_conductor},
            {
                "calificacion": 1,
                "comentario": 1,
                "estado": 1,
                "fecha_creacion": 1,
                "respuesta.texto": 1,
            },
        ).sort("fecha_creacion", -1)

        return [
            {
                "id_resenia": str(resenia["_id"]),
                "calificacion": resenia.get("calificacion"),
                "estado": resenia.get("estado"),
                "comentario": resenia.get("comentario"),
                "fecha": resenia.get("fecha_creacion"),
                "respuesta": (resenia.get("respuesta") or {}).get("texto"),
            }
            for resenia in documentos
        ]
    except PyMongoError:
        raise HTTPException(503, "No se pudieron cargar las reseñas")

@app.delete("/rf8/conductores/{id_conductor}/resenias/{id_resenia}")
def retirar_resenia(
    id_conductor: str,
    id_resenia: str,
    x_api_key: str = Header(default=""),
):
    verificar_clave(x_api_key)

    if not ObjectId.is_valid(id_resenia):
        raise HTTPException(422, "ID de reseña inválido")

    try:
        resultado = base["resenias"].update_one(
            {
                "_id": ObjectId(id_resenia),
                "id_conductor": id_conductor,
                "estado": "PUBLICADA",
            },
            {
    "$set": {
        "estado": "ELIMINADA",
        "fecha_eliminacion": datetime.now(timezone.utc),
    }
},
        )
    except PyMongoError:
        raise HTTPException(503, "No se pudo retirar la reseña")

    if resultado.matched_count == 0:
        raise HTTPException(404, "No se encontró una reseña publicada de este conductor")

    return {"mensaje": "Reseña retirada del perfil"}

    