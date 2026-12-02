import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../modelos/alumno.dart';
import '../modelos/pedido.dart';
import '../modelos/prenda.dart';

// Chrome: 127.0.0.1 (el backend corre en la misma PC).
// Se cambia al correr: flutter run -d chrome --dart-define=URL_BASE=http://127.0.0.1:8000
const urlBase = String.fromEnvironment('URL_BASE', defaultValue: 'http://127.0.0.1:8000');

const _raiz = '$urlBase/uniformes';

class ErrorApi implements Exception {
  final String mensaje;

  const ErrorApi(this.mensaje);

  @override
  String toString() => mensaje;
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
    throw ErrorApi(datos['error']?.toString() ?? 'Error ${respuesta.statusCode}');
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

// POST recomendar/: el servidor corre el modelo con las reglas y devuelve la talla. No registra nada.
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

// POST pedidos/: el servidor vuelve a calcular la talla, registra el pedido y devuelve el folio.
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
