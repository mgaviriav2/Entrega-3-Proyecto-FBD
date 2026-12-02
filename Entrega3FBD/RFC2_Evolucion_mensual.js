db.resenias.aggregate([
  { $match: {
      id_conductor: "1058139441",
      estado: { $ne: "ELIMINADA" },
      fecha_creacion: { $gte: ISODate("2026-01-01"), $lt: ISODate("2027-01-01") } } },
  { $group: {
      _id: { $month: "$fecha_creacion" },
      promedio: { $avg: "$calificacion" },
      total: { $sum: 1 } } },
  { $project: { _id: 0, mes: "$_id", promedio: { $round: ["$promedio", 2] }, total: 1 } },
  { $sort: { mes: 1 } }
])
