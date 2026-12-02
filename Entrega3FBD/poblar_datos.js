use("ISIS2304F07202620")

db.resenias.insertMany([
  // Conductor 0
  { id_pasajero:"1025062675", id_conductor:"1058139441", id_viaje:"M0028", calificacion:NumberInt(5), comentario:"Muy buen viaje", fecha_creacion:ISODate("2026-01-15"), estado:"PUBLICADA", respuesta:{ texto:"Gracias" } },
  { id_pasajero:"1025062676", id_conductor:"1058139441", id_viaje:"M0029", calificacion:NumberInt(4), comentario:"Puntual", fecha_creacion:ISODate("2026-02-10"), estado:"PUBLICADA" },
  { id_pasajero:"1025062677", id_conductor:"1058139441", id_viaje:"M0030", calificacion:NumberInt(3), comentario:"Normal", fecha_creacion:ISODate("2026-03-05"), estado:"PUBLICADA", respuesta:{ texto:"Gracias por el comentario" } },
  { id_pasajero:"1025062675", id_conductor:"1058139441", id_viaje:"M0031", calificacion:NumberInt(2), comentario:"Llegó tarde", fecha_creacion:ISODate("2026-03-18"), estado:"ELIMINADA", fecha_eliminacion:ISODate("2026-03-19") },
  { id_pasajero:"1025062676", id_conductor:"1058139441", id_viaje:"M0032", calificacion:NumberInt(5), comentario:"Excelente conductor", fecha_creacion:ISODate("2026-04-12"), estado:"DESTACADA", respuesta:{ texto:"Muchas gracias" } },
  { id_pasajero:"1025062677", id_conductor:"1058139441", id_viaje:"M0033", calificacion:NumberInt(4), comentario:"Buen trato", fecha_creacion:ISODate("2026-05-20"), estado:"PUBLICADA" },

  // Conductor 1
  { id_pasajero:"1025062675", id_conductor:"1070000001", id_viaje:"M0034", calificacion:NumberInt(3), comentario:"Regular", fecha_creacion:ISODate("2026-01-20"), estado:"PUBLICADA" },
  { id_pasajero:"1025062676", id_conductor:"1070000001", id_viaje:"M0035", calificacion:NumberInt(5), comentario:"Muy amable", fecha_creacion:ISODate("2026-02-14"), estado:"DESTACADA", respuesta:{ texto:"Gracias!" } },
  { id_pasajero:"1025062677", id_conductor:"1070000001", id_viaje:"M0036", calificacion:NumberInt(4), comentario:"Buen viaje", fecha_creacion:ISODate("2026-03-22"), estado:"PUBLICADA", respuesta:{ texto:"Con gusto" } },
  { id_pasajero:"1025062675", id_conductor:"1070000001", id_viaje:"M0037", calificacion:NumberInt(4), comentario:"Todo bien", fecha_creacion:ISODate("2026-04-25"), estado:"PUBLICADA" },

  // Conductor 2
  { id_pasajero:"1025062676", id_conductor:"1070000002", id_viaje:"M0038", calificacion:NumberInt(2), comentario:"Manejo brusco", fecha_creacion:ISODate("2026-02-18"), estado:"PUBLICADA" },
  { id_pasajero:"1025062677", id_conductor:"1070000002", id_viaje:"M0039", calificacion:NumberInt(3), comentario:"Aceptable", fecha_creacion:ISODate("2026-03-30"), estado:"PUBLICADA" },
  { id_pasajero:"1025062675", id_conductor:"1070000002", id_viaje:"M0040", calificacion:NumberInt(2), comentario:"No fue puntual", fecha_creacion:ISODate("2026-05-08"), estado:"PUBLICADA", respuesta:{ texto:"Lamento lo ocurrido" } },

  // Conductor 3
  { id_pasajero:"1025062675", id_conductor:"1070000003", id_viaje:"M0041", calificacion:NumberInt(5), comentario:"Genial", fecha_creacion:ISODate("2026-04-02"), estado:"PUBLICADA" },
  { id_pasajero:"1025062676", id_conductor:"1070000003", id_viaje:"M0042", calificacion:NumberInt(5), comentario:"Recomendado", fecha_creacion:ISODate("2026-05-15"), estado:"PUBLICADA" }
]);

db.calificaciones_pasajeros.insertMany([
  { id_pasajero:"1025062675", id_conductor:"1058139441", id_viaje:"M0028", calificacion:NumberInt(5), comentario:"Excelente pasajero", fecha_creacion:ISODate("2026-01-15") },
  { id_pasajero:"1025062675", id_conductor:"1070000001", id_viaje:"M0037", calificacion:NumberInt(4), fecha_creacion:ISODate("2026-04-25") },
  { id_pasajero:"1025062675", id_conductor:"1070000002", id_viaje:"M0040", calificacion:NumberInt(3), comentario:"Algo demorado", fecha_creacion:ISODate("2026-05-08") },
  { id_pasajero:"1025062676", id_conductor:"1058139441", id_viaje:"M0029", calificacion:NumberInt(4), fecha_creacion:ISODate("2026-02-10") },
  { id_pasajero:"1025062676", id_conductor:"1070000001", id_viaje:"M0035", calificacion:NumberInt(5), fecha_creacion:ISODate("2026-02-14") },
  { id_pasajero:"1025062677", id_conductor:"1058139441", id_viaje:"M0030", calificacion:NumberInt(3), fecha_creacion:ISODate("2026-03-05") }
]);
