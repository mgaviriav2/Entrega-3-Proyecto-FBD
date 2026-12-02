db.resenias.aggregate([
  { $match: {
      id_conductor: "1058139441",
      fecha_creacion: { $gte: ISODate("2026-01-01"), $lt: ISODate("2027-01-01") } } },
  { $facet: {
      indicadores: [
        { $group: {
            _id: null,
            promedio: { $avg: { $cond: [{ $ne: ["$estado", "ELIMINADA"] }, "$calificacion", "$$REMOVE"] } },
            total_recibidas: { $sum: { $cond: [{ $ne: ["$estado", "ELIMINADA"] }, 1, 0] } },
            respondidas: { $sum: { $cond: [{ $ne: [{ $ifNull: ["$respuesta", null] }, null] }, 1, 0] } },
            eliminadas: { $sum: { $cond: [{ $eq: ["$estado", "ELIMINADA"] }, 1, 0] } } } }
      ],
      evolucion: [
        { $match: { estado: { $ne: "ELIMINADA" } } },
        { $group: {
            _id: { $dateToString: { format: "%Y-%m", date: "$fecha_creacion" } },
            promedio: { $avg: "$calificacion" } } },
        { $sort: { _id: 1 } }
      ] } }
])
