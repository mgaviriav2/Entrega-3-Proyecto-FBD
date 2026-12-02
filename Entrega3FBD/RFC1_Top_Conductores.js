var idsZona = ["1058139441","1070000001","1070000002","1070000003"];

db.resenias.aggregate([
  { $match: {
      estado: { $ne: "ELIMINADA" },
      fecha_creacion: { $gte: ISODate("2026-01-01"), $lt: ISODate("2027-01-01") },
      id_conductor: { $in: idsZona } } },
  { $group: {
      _id: "$id_conductor",
      promedio: { $avg: "$calificacion" },
      total_resenas: { $sum: 1 },
      viajes: { $addToSet: "$id_viaje" } } },
  { $project: {
      _id: 0, id_conductor: "$_id",
      promedio: { $round: ["$promedio", 2] },
      total_resenas: 1,
      viajes_con_resena: { $size: "$viajes" } } },
  { $sort: { promedio: -1, total_resenas: -1 } },
  { $limit: 10 }
])
