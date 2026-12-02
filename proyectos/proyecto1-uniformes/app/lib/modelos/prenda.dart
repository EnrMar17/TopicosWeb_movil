class Existencia {
  final String talla;
  final int cantidad;

  const Existencia({required this.talla, required this.cantidad});

  factory Existencia.fromJson(Map<String, dynamic> json) =>
      Existencia(talla: json['talla'] as String, cantidad: json['cantidad'] as int);
}

class Prenda {
  final int id;
  final String nombre;
  final String descripcion;
  final String nivel;
  final double precioMxn;
  // Solo viene en el detalle; en el listado queda vacía.
  final List<Existencia> existencias;

  const Prenda({
    required this.id,
    required this.nombre,
    required this.descripcion,
    required this.nivel,
    required this.precioMxn,
    required this.existencias,
  });

  factory Prenda.fromJson(Map<String, dynamic> json) => Prenda(
    id: json['id'] as int,
    nombre: json['nombre'] as String,
    descripcion: json['descripcion'] as String,
    nivel: json['nivel'] as String,
    precioMxn: (json['precio_mxn'] as num).toDouble(),
    existencias: (json['existencias'] as List<dynamic>? ?? [])
        .map((item) => Existencia.fromJson(item as Map<String, dynamic>))
        .toList(),
  );
}
