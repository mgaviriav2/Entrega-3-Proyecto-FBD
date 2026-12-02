var idsZona = ["1058139441","1070000001","1070000002","1070000003"];
var idsUni  = ["1058139441","1070000001","1070000002"];

db.resenias.aggregate([
  { $match: { estado: { $ne: "ELIMINADA" }, id_conductor: { $in: idsZona } } },
  { $group: {
      _id: "$id_conductor",
      promedio: { $avg: "$calificacion" },
      total: { $sum: 1 },
      con_respuesta: { $sum: { $cond: [{ $ne: [{ $ifNull: ["$respuesta", null] }, null] }, 1, 0] } } } },
  { $setWindowFields: { output: { promedio_zonal: { $avg: "$promedio" } } } },
  { $match: { _id: { $in: idsUni } } },
  { $project: {
      _id: 0, id_conductor: "$_id", total: 1,
      promedio: { $round: ["$promedio", 2] },
      pct_respondidas: { $round: [{ $multiply: [{ $divide: ["$con_respuesta", "$total"] }, 100] }, 1] },
      promedio_zonal: { $round: ["$promedio_zonal", 2] },
      bajo_promedio_zonal: { $lt: ["$promedio", "$promedio_zonal"] } } }
])
