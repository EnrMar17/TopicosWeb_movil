import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../modelos/alumno.dart';
import '../modelos/pedido.dart';
import '../modelos/prenda.dart';
import '../modelos/respuesta_asistente.dart';

// Se cambia con --dart-define=URL_BASE=...
const urlBase = String.fromEnvironment('URL_BASE', defaultValue: 'http://127.0.0.1:8000');

const _raiz = '$urlBase/uniformes';

class ErrorApi implements Exception {
  final String mensaje;

  const ErrorApi(this.mensaje);

  @override
  String toString() => mensaje;
}

// Los errores del servidor vienen en minúscula y sin punto; así se muestran como oración.
String _oracion(String texto) {
  final conMayuscula = '${texto[0].toUpperCase()}${texto.substring(1)}';
  return RegExp(r'[.?!]$').hasMatch(conMayuscula) ? conMayuscula : '$conMayuscula.';
}

// Hace la petición, traduce los fallos de red a ErrorApi y devuelve el JSON decodificado.
Future<Map<String, dynamic>> _enviar(Future<http.Response> peticion) async {
  final http.Response respuesta;
  try {
    respuesta = await peticion.timeout(const Duration(seconds: 30));
  } on TimeoutException {
    throw const ErrorApi('El servidor tardó demasiado en responder.');
  } catch (_) {
    throw const ErrorApi('No se pudo conectar con el servidor ($urlBase). ¿Está corriendo runserver?');
  }

  Map<String, dynamic> datos;
  try {
    datos = jsonDecode(utf8.decode(respuesta.bodyBytes)) as Map<String, dynamic>;
  } catch (_) {
    throw ErrorApi('El servidor respondió ${respuesta.statusCode} sin datos válidos.');
  }

  if (respuesta.statusCode >= 400) {
    final error = datos['error']?.toString() ?? '';
    throw ErrorApi(error.isEmpty ? 'Error ${respuesta.statusCode}' : _oracion(error));
  }
  return datos;
}

Future<List<Prenda>> listarPrendas({String texto = '', String nivel = ''}) async {
  final uri = Uri.parse('$_raiz/catalogo/')
      .replace(queryParameters: {if (texto.isNotEmpty) 'q': texto, if (nivel.isNotEmpty) 'nivel': nivel});
  final datos = await _enviar(http.get(uri));
  return (datos['prendas'] as List<dynamic>)
      .map((item) => Prenda.fromJson(item as Map<String, dynamic>))
      .toList();
}

Future<Prenda> detallePrenda(int id) async {
  final datos = await _enviar(http.get(Uri.parse('$_raiz/catalogo/$id/')));
  return Prenda.fromJson(datos);
}

// POST recomendar/: calcula la talla sin registrar.
Future<Recomendacion> pedirRecomendacion(Alumno alumno) async {
  final datos = await _enviar(
    http.post(
      Uri.parse('$_raiz/recomendar/'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(alumno.toJson()),
    ),
  );
  return Recomendacion.fromJson(datos);
}

// POST pedidos/: registra el pedido y devuelve el folio.
Future<Pedido> registrarPedido(Alumno alumno) async {
  final datos = await _enviar(
    http.post(
      Uri.parse('$_raiz/pedidos/'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(alumno.toJson()),
    ),
  );
  return Pedido.fromJson(datos);
}

Future<Pedido> consultarFolio(String folio) async {
  final datos = await _enviar(http.get(Uri.parse('$_raiz/pedidos/${Uri.encodeComponent(folio)}/')));
  return Pedido.fromJson(datos);
}

// POST asistente/: manda el mensaje del chat.
Future<RespuestaAsistente> preguntarAsistente(String mensaje, Map<String, dynamic> contexto) async {
  final datos = await _enviar(
    http.post(
      Uri.parse('$_raiz/asistente/'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'mensaje': mensaje, 'contexto': contexto}),
    ),
  );
  return RespuestaAsistente.fromJson(datos);
}
