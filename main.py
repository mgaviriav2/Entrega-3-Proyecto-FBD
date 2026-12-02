import os
from datetime import date, datetime, timedelta, timezone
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

@app.get("/rfa1/conductores/{id_conductor}/tablero")
def tablero_conductor(
    id_conductor: str,
    desde: date,
    hasta: date,
    x_api_key: str = Header(default=""),
):
    verificar_clave(x_api_key)

    if desde > hasta:
        raise HTTPException(422, "La fecha inicial debe ser anterior o igual a la final")

    inicio = datetime(desde.year, desde.month, desde.day, tzinfo=timezone.utc)
    fin = datetime(hasta.year, hasta.month, hasta.day, tzinfo=timezone.utc)
    fin += timedelta(days=1)

    consulta = [
        {
            "$match": {
                "id_conductor": id_conductor,
                "fecha_creacion": {"$gte": inicio, "$lt": fin},
            }
        },
        {
            "$facet": {
                "indicadores": [
                    {
                        "$group": {
                            "_id": None,
                            "recibidas": {"$sum": 1},
                            "respondidas": {
                                "$sum": {
                                    "$cond": [
                                        {"$ne": [{"$ifNull": ["$respuesta.texto", ""]}, ""]},
                                        1,
                                        0,
                                    ]
                                }
                            },
                            "eliminadas": {
                                "$sum": {
                                    "$cond": [{"$eq": ["$estado", "ELIMINADA"]}, 1, 0]
                                }
                            },
                            "promedio": {
                                "$avg": {
                                    "$cond": [
                                        {"$eq": ["$estado", "PUBLICADA"]},
                                        "$calificacion",
                                        None,
                                    ]
                                }
                            },
                        }
                    },
                    {"$project": {"_id": 0}},
                ],
                "evolucion": [
                    {"$match": {"estado": "PUBLICADA"}},
                    {
                        "$group": {
                            "_id": {
                                "$dateToString": {
                                    "format": "%Y-%m",
                                    "date": "$fecha_creacion",
                                }
                            },
                            "promedio": {"$avg": "$calificacion"},
                        }
                    },
                    {"$sort": {"_id": 1}},
                    {"$project": {"_id": 0, "mes": "$_id", "promedio": 1}},
                ],
            }
        },
    ]

    try:
        resultado = next(base["resenias"].aggregate(consulta))
    except PyMongoError:
        raise HTTPException(503, "No se pudo cargar el tablero del conductor")

    indicadores = next(
        iter(resultado["indicadores"]),
        {"recibidas": 0, "respondidas": 0, "eliminadas": 0, "promedio": None},
    )

    total = indicadores["recibidas"]
    indicadores["porcentaje_respuesta"] = (
        round(100 * indicadores["respondidas"] / total, 2) if total else 0
    )

    return {"indicadores": indicadores, "evolucion": resultado["evolucion"]}

@app.get("/rfa2/pasajeros/{id_pasajero}/tablero")
def tablero_pasajero(
    id_pasajero: str,
    desde: date,
    hasta: date,
    x_api_key: str = Header(default=""),
):
    verificar_clave(x_api_key)

    if desde > hasta:
        raise HTTPException(422, "La fecha inicial debe ser anterior o igual a la final")

    inicio = datetime(desde.year, desde.month, desde.day, tzinfo=timezone.utc)
    fin = datetime(hasta.year, hasta.month, hasta.day, tzinfo=timezone.utc)
    fin += timedelta(days=1)

    filtro = {
        "$match": {
            "id_pasajero": id_pasajero,
            "fecha_creacion": {"$gte": inicio, "$lt": fin},
        }
    }

    try:
        escritas = next(
            base["resenias"].aggregate([
                filtro,
                {
                    "$group": {
                        "_id": None,
                        "resenias_escritas": {"$sum": 1},
                        "promedio_otorgado": {"$avg": "$calificacion"},
                        "resenias_con_respuesta": {
                            "$sum": {
                                "$cond": [
                                    {"$ne": [{"$ifNull": ["$respuesta.texto", ""]}, ""]},
                                    1,
                                    0,
                                ]
                            }
                        },
                    }
                },
                {"$project": {"_id": 0}},
            ]),
            {
                "resenias_escritas": 0,
                "promedio_otorgado": None,
                "resenias_con_respuesta": 0,
            },
        )

        recibidas = next(
            base["calificaciones_pasajeros"].aggregate([
                filtro,
                {"$group": {"_id": None, "promedio_recibido": {"$avg": "$calificacion"}}},
                {"$project": {"_id": 0}},
            ]),
            {"promedio_recibido": None},
        )
    except PyMongoError:
        raise HTTPException(503, "No se pudo cargar el tablero del pasajero")

    return {"indicadores": {**escritas, **recibidas}}


resenias = base["resenias"]
COL = timezone(timedelta(hours=-5))  # hora de Colombia (sin horario de verano)

# RF1: un pasajero solo puede reseñar una vez cada recorrido
try:
    resenias.create_index([("id_viaje", 1), ("id_pasajero", 1)], unique=True)
except PyMongoError:
    pass


class NuevaResenia(BaseModel):
    id_viaje: str = Field(min_length=1)
    id_conductor: str = Field(min_length=1)
    id_pasajero: str = Field(min_length=1)
    calificacion: int = Field(strict=True, ge=1, le=5)
    comentario: str = Field(min_length=1)


class EdicionResenia(BaseModel):
    id_pasajero: str = Field(min_length=1)
    calificacion: int = Field(strict=True, ge=1, le=5)
    comentario: str = Field(min_length=1)


class TopConductores(BaseModel):
    desde: date
    hasta: date
    ids: list[str] = []          # vacío = sin filtro de conductores


class ComparativoUniversidad(BaseModel):
    idsZona: list[str] = []
    idsUni: list[str] = []


def fecha_col(f):
    if not f:
        return None
    return f.replace(tzinfo=timezone.utc).astimezone(COL).strftime("%Y-%m-%d %H:%M")


def resenia_a_json(r):
    return {
        "id": str(r["_id"]),
        "id_viaje": r.get("id_viaje"),
        "id_conductor": r.get("id_conductor"),
        "id_pasajero": r.get("id_pasajero"),
        "calificacion": r.get("calificacion"),
        "comentario": r.get("comentario"),
        "estado": r.get("estado"),
        "fecha_creacion": fecha_col(r.get("fecha_creacion")),
        "respuesta_texto": (r.get("respuesta") or {}).get("texto"),
        "votos_utiles": r.get("votos_utiles", 0),
    }


def rango_fechas(desde: date, hasta: date):
    inicio = datetime(desde.year, desde.month, desde.day, tzinfo=timezone.utc)
    fin = datetime(hasta.year, hasta.month, hasta.day, tzinfo=timezone.utc) + timedelta(days=1)
    return inicio, fin


# ---------- RF1: crear reseña (la elegibilidad del viaje la valida APEX en Oracle)
@app.post("/resenias", status_code=201)
def crear_resenia(datos: NuevaResenia, x_api_key: str = Header(default="")):
    verificar_clave(x_api_key)

    comentario = datos.comentario.strip()
    if not comentario:
        raise HTTPException(422, "El comentario es obligatorio")

    documento = {
        "id_viaje": datos.id_viaje,
        "id_conductor": datos.id_conductor,
        "id_pasajero": datos.id_pasajero,
        "calificacion": datos.calificacion,
        "comentario": comentario,
        "fecha_creacion": datetime.now(timezone.utc),
        "estado": "PUBLICADA",
    }

    try:
        resenias.insert_one(documento)
    except DuplicateKeyError:
        raise HTTPException(409, "Ya reseñaste este recorrido")
    except PyMongoError:
        raise HTTPException(503, "No se pudo guardar en MongoDB")

    return {"mensaje": "Reseña guardada"}


# ---------- RF2: editar reseña propia (no si fue eliminada)
@app.put("/resenias/{id_resenia}")
def editar_resenia(
    id_resenia: str, datos: EdicionResenia, x_api_key: str = Header(default="")
):
    verificar_clave(x_api_key)

    if not ObjectId.is_valid(id_resenia):
        raise HTTPException(422, "ID de reseña inválido")
    comentario = datos.comentario.strip()
    if not comentario:
        raise HTTPException(422, "El comentario es obligatorio")

    try:
        resultado = resenias.update_one(
            {
                "_id": ObjectId(id_resenia),
                "id_pasajero": datos.id_pasajero,
                "estado": {"$ne": "ELIMINADA"},
            },
            {"$set": {
                "calificacion": datos.calificacion,
                "comentario": comentario,
                "fecha_edicion": datetime.now(timezone.utc),
            }},
        )
    except PyMongoError:
        raise HTTPException(503, "No se pudo editar la reseña")

    if resultado.matched_count == 0:
        raise HTTPException(409, "La reseña no existe, no es tuya o fue eliminada")
    return {"mensaje": "Reseña actualizada"}


# ---------- RF3: eliminar reseña propia (borrado lógico)
@app.delete("/resenias/{id_resenia}")
def eliminar_resenia(
    id_resenia: str, id_pasajero: str, x_api_key: str = Header(default="")
):
    verificar_clave(x_api_key)

    if not ObjectId.is_valid(id_resenia):
        raise HTTPException(422, "ID de reseña inválido")

    try:
        resultado = resenias.update_one(
            {
                "_id": ObjectId(id_resenia),
                "id_pasajero": id_pasajero,
                "estado": {"$ne": "ELIMINADA"},
            },
            {"$set": {
                "estado": "ELIMINADA",
                "fecha_eliminacion": datetime.now(timezone.utc),
                "eliminada_por": "PASAJERO",
            }},
        )
    except PyMongoError:
        raise HTTPException(503, "No se pudo eliminar la reseña")

    if resultado.matched_count == 0:
        raise HTTPException(409, "La reseña no existe, no es tuya o ya fue eliminada")
    return {"mensaje": "Reseña eliminada"}


# ---------- RF4: reseñas publicadas de un conductor (orden = fecha | utilidad)
@app.get("/resenias/conductor/{id_conductor}")
def resenias_de_conductor(
    id_conductor: str, orden: str = "fecha", x_api_key: str = Header(default="")
):
    verificar_clave(x_api_key)

    criterio = (
        [("votos_utiles", -1), ("fecha_creacion", -1)]
        if orden == "utilidad"
        else [("fecha_creacion", -1)]
    )
    try:
        documentos = resenias.find(
            {"id_conductor": id_conductor, "estado": {"$ne": "ELIMINADA"}}
        ).sort(criterio)
        return [resenia_a_json(r) for r in documentos]
    except PyMongoError:
        raise HTTPException(503, "No se pudieron cargar las reseñas")


@app.get("/resenias/pasajero/{id_pasajero}")
def resenias_de_pasajero(id_pasajero: str, x_api_key: str = Header(default="")):
    verificar_clave(x_api_key)

    try:
        documentos = resenias.find({"id_pasajero": id_pasajero}).sort("fecha_creacion", -1)
        return [resenia_a_json(r) for r in documentos]
    except PyMongoError:
        raise HTTPException(503, "No se pudo cargar el historial")


@app.post("/rfc/top")
def top_conductores(datos: TopConductores, x_api_key: str = Header(default="")):
    verificar_clave(x_api_key)

    if datos.desde > datos.hasta:
        raise HTTPException(422, "La fecha inicial debe ser anterior o igual a la final")
    inicio, fin = rango_fechas(datos.desde, datos.hasta)

    filtro = {"estado": {"$ne": "ELIMINADA"}, "fecha_creacion": {"$gte": inicio, "$lt": fin}}
    if datos.ids:
        filtro["id_conductor"] = {"$in": datos.ids}

    consulta = [
        {"$match": filtro},
        {"$group": {
            "_id": "$id_conductor",
            "promedio": {"$avg": "$calificacion"},
            "total_resenas": {"$sum": 1},
        }},
        {"$project": {
            "_id": 0,
            "id_conductor": "$_id",
            "promedio": {"$round": ["$promedio", 2]},
            "total_resenas": 1,
        }},
        {"$sort": {"promedio": -1, "total_resenas": -1}},
        {"$limit": 10},
    ]
    try:
        return list(resenias.aggregate(consulta))
    except PyMongoError:
        raise HTTPException(503, "No se pudo calcular el top de conductores")


@app.get("/rfc/evolucion/{id_conductor}")
def evolucion_conductor(id_conductor: str, anio: int, x_api_key: str = Header(default="")):
    verificar_clave(x_api_key)

    inicio = datetime(anio, 1, 1, tzinfo=timezone.utc)
    fin = datetime(anio + 1, 1, 1, tzinfo=timezone.utc)
    consulta = [
        {"$match": {
            "id_conductor": id_conductor,
            "estado": {"$ne": "ELIMINADA"},
            "fecha_creacion": {"$gte": inicio, "$lt": fin},
        }},
        {"$group": {
            "_id": {"$month": "$fecha_creacion"},
            "promedio": {"$avg": "$calificacion"},
            "total": {"$sum": 1},
        }},
        {"$project": {
            "_id": 0,
            "mes": "$_id",
            "promedio": {"$round": ["$promedio", 2]},
            "total": 1,
        }},
        {"$sort": {"mes": 1}},
    ]
    try:
        return list(resenias.aggregate(consulta))
    except PyMongoError:
        raise HTTPException(503, "No se pudo calcular la evolución")


@app.post("/rfc/universidad")
def comparativo_universidad(
    datos: ComparativoUniversidad, x_api_key: str = Header(default="")
):
    verificar_clave(x_api_key)

    consulta = [
        {"$match": {"estado": {"$ne": "ELIMINADA"}, "id_conductor": {"$in": datos.idsZona}}},
        {"$group": {
            "_id": "$id_conductor",
            "promedio": {"$avg": "$calificacion"},
            "total": {"$sum": 1},
            "con_respuesta": {"$sum": {"$cond": [
                {"$ne": [{"$ifNull": ["$respuesta.texto", ""]}, ""]}, 1, 0
            ]}},
        }},
        {"$setWindowFields": {"output": {"promedio_zonal": {"$avg": "$promedio"}}}},
        {"$match": {"_id": {"$in": datos.idsUni}}},
        {"$project": {
            "_id": 0,
            "id_conductor": "$_id",
            "total": 1,
            "promedio": {"$round": ["$promedio", 2]},
            "pct_respondidas": {"$round": [
                {"$multiply": [{"$divide": ["$con_respuesta", "$total"]}, 100]}, 1
            ]},
            "promedio_zonal": {"$round": ["$promedio_zonal", 2]},
            "bajo_promedio_zonal": {"$lt": ["$promedio", "$promedio_zonal"]},
        }},
    ]
    try:
        return list(resenias.aggregate(consulta))
    except PyMongoError:
        raise HTTPException(503, "No se pudo calcular el comparativo")
