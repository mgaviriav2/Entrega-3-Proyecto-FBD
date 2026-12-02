// Reseñas escritas
db.resenias.aggregate([
  { $match: {
      id_pasajero: "1025062675",
      fecha_creacion: { $gte: ISODate("2026-01-01"), $lt: ISODate("2027-01-01") } } },
  { $group: {
      _id: null,
      total_escritas: { $sum: 1 },
      promedio_otorgado: { $avg: "$calificacion" },
      con_respuesta: { $sum: { $cond: [{ $ne: [{ $ifNull: ["$respuesta", null] }, null] }, 1, 0] } } } }
])

// Calificación recibida de conductores
db.calificaciones_pasajeros.aggregate([
  { $match: {
      id_pasajero: "1025062675",
      fecha_creacion: { $gte: ISODate("2026-01-01"), $lt: ISODate("2027-01-01") } } },
  { $group: { _id: null, promedio_recibido: { $avg: "$calificacion" } } }
])
