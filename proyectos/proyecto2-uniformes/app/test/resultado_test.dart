import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:uniformes_app/modelos/alumno.dart';
import 'package:uniformes_app/modelos/pedido.dart';
import 'package:uniformes_app/pantallas/pedido_registrado.dart';
import 'package:uniformes_app/pantallas/resultado_recomendacion.dart';

const prendaJson = {'id': 10, 'nombre': 'Suéter', 'descripcion': '', 'nivel': 'primaria', 'precio_mxn': 270.0};

Map<String, dynamic> datos({required bool corregida}) => {
  'prenda': prendaJson,
  'talla': corregida ? '14' : '12',
  'confianza': 0.94,
  'preferida_por_modelo': '12',
  'corregida_por_reglas': corregida,
  'motivo': corregida ? 'el modelo prefería la 12, pero está agotada' : 'árbol de decisión, confianza 94%',
  'ranking': [
    {'talla': '12', 'confianza': 0.94},
  ],
  'descartadas': corregida
      ? [
          {'talla': '12', 'confianza': 0.94, 'razon': 'la talla 12 está agotada'},
        ]
      : [],
};

Pedido pedido({required bool corregida}) => Pedido.fromJson({
  ...datos(corregida: corregida),
  'folio': '5AA4AC92',
  'estado': 'registrado',
});

Recomendacion recomendacion({required bool corregida}) => Recomendacion.fromJson(datos(corregida: corregida));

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

Future<void> mostrar(WidgetTester tester, Recomendacion resultado, {Alumno? alumno}) async {
  tester.view.physicalSize = const Size(900, 2400);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(MaterialApp(home: PantallaResultado(resultado: resultado, alumno: alumno)));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('dice con qué modelo se calculó la talla', (tester) async {
    await mostrar(tester, recomendacion(corregida: false), alumno: alumno);
    expect(find.text('Modelo: Árbol de decisión'), findsOneWidget);

    await mostrar(tester, Recomendacion.fromJson({...datos(corregida: false), 'modelo': 'bosque'}));
    expect(find.text('Modelo: Random Forest'), findsOneWidget);
  });

  group('pedido ya registrado', () {
    testWidgets('cuando las reglas corrigen, la pantalla lo dice y muestra la talla final y el folio', (tester) async {
      await mostrar(tester, pedido(corregida: true));
      expect(find.text('14'), findsWidgets);
      expect(find.text('Las reglas corrigieron al modelo'), findsOneWidget);
      expect(find.text('Talla elegida por las reglas de la tienda'), findsOneWidget);
      expect(find.text('Pedido registrado'), findsOneWidget);
      expect(find.text('Folio: 5AA4AC92'), findsOneWidget);
      expect(find.text('Detalle del pedido'), findsOneWidget);
    });

    testWidgets('cuando el modelo acierta, muestra su confianza', (tester) async {
      await mostrar(tester, pedido(corregida: false));
      expect(find.text('Las reglas aceptaron la talla del modelo'), findsOneWidget);
      expect(find.text('Confianza del modelo en esta talla: 94 %'), findsOneWidget);
      expect(find.text('Las reglas corrigieron al modelo'), findsNothing);
    });

    testWidgets('tiene botones para regresar y volver al inicio, y ninguno para registrar', (tester) async {
      await mostrar(tester, pedido(corregida: true));
      expect(find.text('Regresar'), findsOneWidget);
      expect(find.text('Ir al inicio'), findsOneWidget);
      expect(find.text('Registrar pedido'), findsNothing);
    });
  });

  group('recomendación que todavía no se registra', () {
    testWidgets('muestra la talla y avisa que falta registrar, sin folio', (tester) async {
      await mostrar(tester, recomendacion(corregida: true), alumno: alumno);
      expect(find.text('14'), findsWidgets);
      expect(find.text('Las reglas corrigieron al modelo'), findsOneWidget);
      expect(find.text('Pedido sin registrar'), findsOneWidget);
      expect(find.text('Recomendación'), findsOneWidget);
      expect(find.textContaining('Folio:'), findsNothing);
      expect(find.text('Registrar pedido'), findsOneWidget);
      expect(find.text('Ir al inicio'), findsNothing);
    });

    testWidgets('al registrar, manda el formulario a pedidos/ y abre el comprobante con el folio', (tester) async {
      late http.Request enviada;
      await http.runWithClient(() async {
        await mostrar(tester, recomendacion(corregida: true), alumno: alumno);
        await tester.tap(find.text('Registrar pedido'));
        await tester.pumpAndSettle();
      }, () => MockClient((peticion) async {
        enviada = peticion;
        return http.Response.bytes(
          utf8.encode(jsonEncode({...datos(corregida: true), 'folio': 'ABC12345', 'estado': 'registrado'})),
          201,
          headers: {'content-type': 'application/json'},
        );
      }));

      expect(enviada.method, 'POST');
      expect(enviada.url.path, '/uniformes/pedidos/');
      expect(jsonDecode(enviada.body)['prenda_id'], 10);
      expect(find.byType(PantallaPedidoRegistrado), findsOneWidget);
      expect(find.text('Folio: ABC12345'), findsOneWidget);
      expect(find.text('Pedido sin registrar'), findsNothing);
      expect(find.text('Ranking de tallas'), findsNothing);
    });

    testWidgets('si el servidor rechaza el registro, muestra el error y deja volver a intentar', (tester) async {
      await http.runWithClient(() async {
        await mostrar(tester, recomendacion(corregida: true), alumno: alumno);
        await tester.tap(find.text('Registrar pedido'));
        await tester.pumpAndSettle();
      }, () => MockClient((_) async => http.Response.bytes(
            utf8.encode(jsonEncode({'error': 'no hay una talla adecuada'})),
            409,
            headers: {'content-type': 'application/json'},
          )));

      expect(find.text('No hay una talla adecuada.'), findsOneWidget);
      expect(find.text('Pedido sin registrar'), findsOneWidget);
      expect(find.text('Registrar pedido'), findsOneWidget);
    });
  });

  group('comprobante después de registrar', () {
    Future<void> mostrarComprobante(WidgetTester tester, Pedido pedido) async {
      tester.view.physicalSize = const Size(900, 2400);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(MaterialApp(home: PantallaPedidoRegistrado(pedido: pedido)));
      await tester.pumpAndSettle();
    }

    testWidgets('muestra el folio y un resumen corto, sin repetir la recomendación', (tester) async {
      await mostrarComprobante(tester, pedido(corregida: true));
      expect(find.text('Folio: 5AA4AC92'), findsOneWidget);
      expect(find.text('Suéter · Primaria'), findsOneWidget);
      expect(find.text('14 (elegida por las reglas)'), findsOneWidget);
      expect(find.text('Árbol de decisión'), findsOneWidget);
      expect(find.text('Ranking de tallas'), findsNothing);
      expect(find.text('Ir al inicio'), findsOneWidget);
    });

    testWidgets('«Cómo se decidió» abre la recomendación completa del pedido', (tester) async {
      await mostrarComprobante(tester, pedido(corregida: true));
      await tester.tap(find.text('Cómo se decidió'));
      await tester.pumpAndSettle();
      expect(find.byType(PantallaResultado), findsOneWidget);
      expect(find.text('Las reglas corrigieron al modelo'), findsOneWidget);
    });
  });
}
