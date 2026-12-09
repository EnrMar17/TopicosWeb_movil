import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:uniformes_app/modelos/respuesta_asistente.dart';
import 'package:uniformes_app/pantallas/chat_asistente.dart';
import 'package:uniformes_app/servicios/api_uniformes.dart';

http.Response json(Object datos, [int codigo = 200]) =>
    http.Response.bytes(utf8.encode(jsonEncode(datos)), codigo, headers: {'content-type': 'application/json'});

const prenda = {'id': 10, 'nombre': 'Suéter', 'descripcion': 'Azul', 'nivel': 'primaria', 'precio_mxn': 270.0};

Map<String, dynamic> respuestaConFicha() => {
  'intencion': 'pedir_talla',
  'confianza': 0.91,
  'respuesta': 'Talla sugerida por el recomendador: 14.',
  'accion': 'abrir_catalogo',
  'contexto': {'prenda': 'Suéter', 'nivel': 'primaria'},
  'ficha': {
    'prenda_id': 10,
    'prenda': 'Suéter',
    'nivel': 'primaria',
    'precio_mxn': 270,
    'existencias': [
      {'talla': '12', 'cantidad': 0},
      {'talla': '14', 'cantidad': 12},
    ],
    'talla': '14',
    'motivo': 'La talla 12 está agotada.',
    'datos': '138 cm, 34 kg',
  },
  'productos': [prenda],
};

void main() {
  group('RespuestaAsistente.fromJson', () {
    test('lee una respuesta con ficha de talla y productos', () {
      final respuesta = RespuestaAsistente.fromJson(respuestaConFicha());
      expect(respuesta.intencion, 'pedir_talla');
      expect(respuesta.accion, 'abrir_catalogo');
      expect(respuesta.contexto, {'prenda': 'Suéter', 'nivel': 'primaria'});
      expect(respuesta.ficha!.talla, '14');
      expect(respuesta.ficha!.existencias.map((e) => e.cantidad), [0, 12]);
      expect(respuesta.productos.single.nombre, 'Suéter');
      expect(respuesta.pedido, isNull);
    });

    test('una respuesta simple deja vacío todo lo opcional', () {
      final respuesta = RespuestaAsistente.fromJson({'intencion': 'saludo', 'confianza': 1, 'respuesta': 'Hola'});
      expect(respuesta.confianza, 1.0);
      expect(respuesta.ficha, isNull);
      expect(respuesta.folio, isNull);
      expect(respuesta.contexto, isNull);
      expect(respuesta.productos, isEmpty);
    });

    test('la ficha sin talla es solo la tarjeta de existencias', () {
      final json = respuestaConFicha();
      (json['ficha'] as Map<String, dynamic>)
        ..remove('talla')
        ..remove('motivo')
        ..remove('datos');
      final ficha = RespuestaAsistente.fromJson(json).ficha!;
      expect(ficha.talla, isNull);
      expect(ficha.existencias, hasLength(2));
    });

    test('un campo obligatorio que falta provoca un error', () {
      expect(() => RespuestaAsistente.fromJson({'intencion': 'saludo'}), throwsA(isA<TypeError>()));
    });
  });

  group('preguntarAsistente', () {
    test('manda el mensaje y el contexto por POST y lee la respuesta', () async {
      late http.Request enviada;
      final respuesta = await http.runWithClient(
        () => preguntarAsistente('¿qué talla le compro?', {'nivel': 'primaria'}),
        () => MockClient((peticion) async {
          enviada = peticion;
          return json(respuestaConFicha());
        }),
      );
      expect(enviada.method, 'POST');
      expect(enviada.url.path, '/uniformes/asistente/');
      expect(jsonDecode(enviada.body), {'mensaje': '¿qué talla le compro?', 'contexto': {'nivel': 'primaria'}});
      expect(respuesta.ficha!.talla, '14');
    });

    test('un error del servidor llega como ErrorApi con su mensaje', () {
      expect(
        http.runWithClient(
          () => preguntarAsistente('x' * 600, {}),
          () => MockClient((_) async => json({'error': 'el mensaje no puede pasar de 500 caracteres'}, 400)),
        ),
        throwsA(isA<ErrorApi>().having((e) => e.mensaje, 'mensaje', contains('no puede pasar de 500'))),
      );
    });
  });

  group('pantalla del chat', () {
    testWidgets('muestra la bienvenida con los tres atajos', (tester) async {
      await tester.pumpWidget(const MaterialApp(home: PantallaChatAsistente()));
      expect(find.text('¡Hola! Soy tu asistente de uniformes'), findsOneWidget);
      expect(find.text('Saber qué talla comprar'), findsOneWidget);
      expect(find.text('Revisar mi pedido'), findsOneWidget);
      expect(find.text('Cambiar de talla'), findsOneWidget);
    });

    testWidgets('manda la pregunta y muestra la respuesta con su tarjeta de talla', (tester) async {
      tester.view.physicalSize = const Size(900, 2400);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      late http.Request enviada;

      await http.runWithClient(() async {
        await tester.pumpWidget(const MaterialApp(home: PantallaChatAsistente()));
        await tester.enterText(find.byType(TextField), '¿qué talla le compro a mi hijo?');
        await tester.testTextInput.receiveAction(TextInputAction.send);
        await tester.pumpAndSettle();
      }, () => MockClient((peticion) async {
        enviada = peticion;
        return json(respuestaConFicha());
      }));

      expect(jsonDecode(enviada.body)['mensaje'], '¿qué talla le compro a mi hijo?');
      expect(find.text('¿qué talla le compro a mi hijo?'), findsOneWidget); // lo que escribió el comprador
      expect(find.text('Talla sugerida por el recomendador: 14.'), findsOneWidget); // lo que contestó el asistente
      expect(find.text('Talla sugerida'), findsOneWidget); // la tarjeta
      expect(find.text('La talla 12 está agotada.'), findsOneWidget);
    });

    testWidgets('en el segundo mensaje manda de vuelta los datos que el servidor ya entendió', (tester) async {
      tester.view.physicalSize = const Size(900, 2400);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      final cuerpos = <Map<String, dynamic>>[];

      await http.runWithClient(() async {
        await tester.pumpWidget(const MaterialApp(home: PantallaChatAsistente()));
        // Se empieza con la conversación vacía.
        final borrar = find.byTooltip('Borrar conversación');
        if (borrar.evaluate().isNotEmpty) {
          await tester.tap(borrar);
          await tester.pump();
        }
        for (final mensaje in ['suéter de primaria', 'pesa 34 kg']) {
          await tester.enterText(find.byType(TextField), mensaje);
          await tester.testTextInput.receiveAction(TextInputAction.send);
          await tester.pumpAndSettle();
        }
      }, () => MockClient((peticion) async {
        cuerpos.add(jsonDecode(peticion.body) as Map<String, dynamic>);
        return json({
          'intencion': 'pedir_talla',
          'confianza': 0.9,
          'respuesta': 'Me falta la estatura.',
          'contexto': {'prenda': 'Suéter', 'nivel': 'primaria'},
        });
      }));

      expect(cuerpos, hasLength(2));
      expect(cuerpos[0]['contexto'], isEmpty);
      expect(cuerpos[1]['contexto'], {'prenda': 'Suéter', 'nivel': 'primaria'});
    });

    testWidgets('si el servidor falla muestra el error en el chat y no se rompe', (tester) async {
      tester.view.physicalSize = const Size(900, 2400);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);

      await http.runWithClient(() async {
        await tester.pumpWidget(const MaterialApp(home: PantallaChatAsistente()));
        await tester.enterText(find.byType(TextField), 'hola');
        await tester.testTextInput.receiveAction(TextInputAction.send);
        await tester.pumpAndSettle();
      }, () => MockClient((_) async => json({'error': 'el asistente no está disponible'}, 503)));

      expect(find.text('El asistente no está disponible.'), findsOneWidget);
    });
  });
}
