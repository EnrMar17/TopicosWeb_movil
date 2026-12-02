import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:uniformes_app/modelos/alumno.dart';
import 'package:uniformes_app/modelos/pedido.dart';
import 'package:uniformes_app/servicios/api_uniformes.dart';

// Respuesta JSON con acentos: el servicio debe leerla como UTF-8.
http.Response json(Object datos, [int codigo = 200]) =>
    http.Response.bytes(utf8.encode(jsonEncode(datos)), codigo, headers: {'content-type': 'application/json'});

const alumno = Alumno(
  prendaId: 10,
  nombreAlumno: 'Ana',
  estaturaCm: 138,
  pesoKg: 34,
  edadAnios: 9.5,
  genero: 'nina',
  ajuste: 'normal',
  crecimiento: true,
);

// Ejecuta `prueba` con un cliente HTTP falso, sin red.
Future<T> conServidor<T>(Future<T> Function() prueba, http.Response Function(http.Request) servidor) {
  return http.runWithClient(prueba, () => MockClient((peticion) async => servidor(peticion)));
}

void main() {
  test('listarPrendas pide el catálogo con la búsqueda y lee las prendas', () async {
    late Uri pedida;
    final prendas = await conServidor(() => listarPrendas(texto: 'sueter'), (peticion) {
      pedida = peticion.url;
      return json({
        'prendas': [
          {'id': 10, 'nombre': 'Suéter', 'descripcion': 'Azul', 'nivel': 'primaria', 'precio_mxn': 270.0},
        ],
      });
    });
    expect(pedida.path, '/uniformes/catalogo/');
    expect(pedida.queryParameters['q'], 'sueter');
    expect(prendas.single.nombre, 'Suéter');
  });

  test('listarPrendas sin texto no manda el parámetro q', () async {
    late Uri pedida;
    await conServidor(() => listarPrendas(), (peticion) {
      pedida = peticion.url;
      return json({'prendas': []});
    });
    expect(pedida.queryParameters.containsKey('q'), isFalse);
  });

  const prendaJson = {'id': 10, 'nombre': 'Suéter', 'descripcion': '', 'nivel': 'primaria', 'precio_mxn': 270.0};

  test('pedirRecomendacion manda el formulario por POST a recomendar/ y lee la talla, sin folio', () async {
    late http.Request enviada;
    final recomendacion = await conServidor(() => pedirRecomendacion(alumno), (peticion) {
      enviada = peticion;
      return json({
        'prenda': prendaJson,
        'talla': '14',
        'confianza': 0.0,
        'preferida_por_modelo': '12',
        'corregida_por_reglas': true,
        'motivo': 'la 12 está agotada',
      });
    });
    expect(enviada.method, 'POST');
    expect(enviada.url.path, '/uniformes/recomendar/');
    expect(enviada.headers['Content-Type'], contains('application/json'));
    expect(jsonDecode(enviada.body)['prenda_id'], 10);
    expect(jsonDecode(enviada.body)['crecimiento'], 1);
    expect(recomendacion.talla, '14');
    expect(recomendacion.corregidaPorReglas, isTrue);
    expect(recomendacion, isNot(isA<Pedido>())); // todavía no hay pedido ni folio
  });

  test('registrarPedido manda el mismo formulario a pedidos/ y lee el folio', () async {
    late http.Request enviada;
    final pedido = await conServidor(() => registrarPedido(alumno), (peticion) {
      enviada = peticion;
      return json({
        'folio': 'ABC12345',
        'estado': 'registrado',
        'prenda': prendaJson,
        'nombre_alumno': 'Ana',
        'talla': '14',
        'confianza': 0.0,
        'preferida_por_modelo': '12',
        'corregida_por_reglas': true,
        'motivo': 'la 12 está agotada',
      }, 201);
    });
    expect(enviada.method, 'POST');
    expect(enviada.url.path, '/uniformes/pedidos/');
    expect(jsonDecode(enviada.body)['prenda_id'], 10);
    expect(pedido.folio, 'ABC12345');
    expect(pedido.nombreAlumno, 'Ana');
  });

  test('un error al registrar llega como ErrorApi con el mensaje del servidor', () {
    expect(
      conServidor(() => registrarPedido(alumno), (_) => json({'error': 'no hay una talla adecuada'}, 409)),
      throwsA(isA<ErrorApi>().having((e) => e.mensaje, 'mensaje', 'no hay una talla adecuada')),
    );
  });

  test('consultarFolio pide el pedido por su folio', () async {
    late Uri pedida;
    await conServidor(() => consultarFolio('5AA4AC92'), (peticion) {
      pedida = peticion.url;
      return json({'error': 'folio no encontrado'}, 404);
    }).then((_) {}, onError: (_) {});
    expect(pedida.path, '/uniformes/pedidos/5AA4AC92/');
  });

  group('errores', () {
    test('un error del servidor muestra su mensaje', () {
      expect(
        conServidor(() => pedirRecomendacion(alumno), (_) => json({'error': 'la edad 20 no corresponde a primaria'}, 422)),
        throwsA(isA<ErrorApi>().having((e) => e.mensaje, 'mensaje', 'la edad 20 no corresponde a primaria')),
      );
    });

    test('un error sin mensaje muestra el código', () {
      expect(
        conServidor(() => consultarFolio('X'), (_) => json({'otro': 1}, 500)),
        throwsA(isA<ErrorApi>().having((e) => e.mensaje, 'mensaje', 'Error 500')),
      );
    });

    test('una respuesta que no es JSON se explica en lugar de romper la app', () {
      expect(
        conServidor(() => listarPrendas(), (_) => http.Response('<html>500</html>', 500)),
        throwsA(isA<ErrorApi>().having((e) => e.mensaje, 'mensaje', contains('respondió 500 sin datos válidos'))),
      );
    });

    test('sin conexión avisa que no se pudo conectar', () {
      expect(
        http.runWithClient(() => listarPrendas(), () => MockClient((_) async => throw http.ClientException('sin red'))),
        throwsA(isA<ErrorApi>().having((e) => e.mensaje, 'mensaje', contains('No se pudo conectar'))),
      );
    });

    test('ErrorApi se muestra como su mensaje', () {
      expect(const ErrorApi('hola').toString(), 'hola');
    });
  });
}
