import 'prenda.dart';

class ItemRanking {
  final String talla;
  final double confianza;

  const ItemRanking({required this.talla, required this.confianza});

  factory ItemRanking.fromJson(Map<String, dynamic> json) =>
      ItemRanking(talla: json['talla'] as String, confianza: (json['confianza'] as num).toDouble());
}

class Descartada {
  final String talla;
  final double confianza;
  final String razon;

  const Descartada({required this.talla, required this.confianza, required this.razon});

  factory Descartada.fromJson(Map<String, dynamic> json) => Descartada(
    talla: json['talla'] as String,
    confianza: (json['confianza'] as num).toDouble(),
    razon: json['razon'] as String,
  );
}

List<ItemRanking> _ranking(Map<String, dynamic> json) => (json['ranking'] as List<dynamic>? ?? [])
    .map((item) => ItemRanking.fromJson(item as Map<String, dynamic>))
    .toList();

List<Descartada> _descartadas(Map<String, dynamic> json) => (json['descartadas'] as List<dynamic>? ?? [])
    .map((item) => Descartada.fromJson(item as Map<String, dynamic>))
    .toList();

// Respuesta de recomendar/, todavía sin folio.
class Recomendacion {
  final Prenda prenda;
  // arbol, bosque o red.
  final String modelo;
  final String talla;
  final double confianza;
  final String preferidaPorModelo;
  final bool corregidaPorReglas;
  final String motivo;
  final List<ItemRanking> ranking;
  final List<Descartada> descartadas;

  const Recomendacion({
    required this.prenda,
    this.modelo = 'arbol',
    required this.talla,
    required this.confianza,
    required this.preferidaPorModelo,
    required this.corregidaPorReglas,
    required this.motivo,
    required this.ranking,
    required this.descartadas,
  });

  factory Recomendacion.fromJson(Map<String, dynamic> json) => Recomendacion(
    prenda: Prenda.fromJson(json['prenda'] as Map<String, dynamic>),
    modelo: json['modelo'] as String? ?? 'arbol',
    talla: json['talla'] as String,
    confianza: (json['confianza'] as num).toDouble(),
    preferidaPorModelo: json['preferida_por_modelo'] as String,
    corregidaPorReglas: json['corregida_por_reglas'] as bool,
    motivo: json['motivo'] as String,
    ranking: _ranking(json),
    descartadas: _descartadas(json),
  );
}

// Recomendación ya registrada, con folio.
class Pedido extends Recomendacion {
  final String folio;
  final String estado;
  final String nombreAlumno;

  const Pedido({
    required this.folio,
    required this.estado,
    required this.nombreAlumno,
    required super.prenda,
    super.modelo,
    required super.talla,
    required super.confianza,
    required super.preferidaPorModelo,
    required super.corregidaPorReglas,
    required super.motivo,
    required super.ranking,
    required super.descartadas,
  });

  factory Pedido.fromJson(Map<String, dynamic> json) => Pedido(
    folio: json['folio'] as String,
    estado: json['estado'] as String,
    nombreAlumno: json['nombre_alumno'] as String? ?? '',
    prenda: Prenda.fromJson(json['prenda'] as Map<String, dynamic>),
    modelo: json['modelo'] as String? ?? 'arbol',
    talla: json['talla'] as String,
    confianza: (json['confianza'] as num).toDouble(),
    preferidaPorModelo: json['preferida_por_modelo'] as String,
    corregidaPorReglas: json['corregida_por_reglas'] as bool,
    motivo: json['motivo'] as String,
    ranking: _ranking(json),
    descartadas: _descartadas(json),
  );
}
