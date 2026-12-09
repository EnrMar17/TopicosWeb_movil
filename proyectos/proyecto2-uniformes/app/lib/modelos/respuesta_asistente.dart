import 'pedido.dart';
import 'prenda.dart';

// La talla (o las existencias) de una prenda, para mostrarlas en una tarjeta.
class FichaTalla {
  final int prendaId;
  final String prenda;
  final String nivel;
  final double precioMxn;
  final List<Existencia> existencias;
  // Solo vienen cuando el recomendador ya sugirió una talla.
  final String? talla;
  final String? motivo;
  final String? datos;

  const FichaTalla({
    required this.prendaId,
    required this.prenda,
    required this.nivel,
    required this.precioMxn,
    required this.existencias,
    required this.talla,
    required this.motivo,
    required this.datos,
  });

  factory FichaTalla.fromJson(Map<String, dynamic> json) => FichaTalla(
    prendaId: json['prenda_id'] as int,
    prenda: json['prenda'] as String,
    nivel: json['nivel'] as String,
    precioMxn: (json['precio_mxn'] as num).toDouble(),
    existencias: (json['existencias'] as List<dynamic>)
        .map((item) => Existencia.fromJson(item as Map<String, dynamic>))
        .toList(),
    talla: json['talla'] as String?,
    motivo: json['motivo'] as String?,
    datos: json['datos'] as String?,
  );
}

// Respuesta de POST /uniformes/asistente/.
class RespuestaAsistente {
  final String intencion;
  final double confianza;
  final String respuesta;
  final String? folio;
  // Si viene 'abrir_catalogo', la pantalla ofrece un botón para ir al catálogo.
  final String? accion;
  // Se manda de vuelta en el siguiente mensaje.
  final Map<String, dynamic>? contexto;
  final FichaTalla? ficha;
  final Pedido? pedido;
  final List<Prenda> productos;

  const RespuestaAsistente({
    required this.intencion,
    required this.confianza,
    required this.respuesta,
    required this.folio,
    required this.accion,
    required this.contexto,
    required this.ficha,
    required this.pedido,
    required this.productos,
  });

  factory RespuestaAsistente.fromJson(Map<String, dynamic> json) {
    final ficha = json['ficha'] as Map<String, dynamic>?;
    final pedido = json['pedido'] as Map<String, dynamic>?;
    return RespuestaAsistente(
      intencion: json['intencion'] as String,
      confianza: (json['confianza'] as num).toDouble(),
      respuesta: json['respuesta'] as String,
      folio: json['folio'] as String?,
      accion: json['accion'] as String?,
      contexto: json['contexto'] as Map<String, dynamic>?,
      ficha: ficha == null ? null : FichaTalla.fromJson(ficha),
      pedido: pedido == null ? null : Pedido.fromJson(pedido),
      productos: (json['productos'] as List<dynamic>? ?? [])
          .map((item) => Prenda.fromJson(item as Map<String, dynamic>))
          .toList(),
    );
  }
}
