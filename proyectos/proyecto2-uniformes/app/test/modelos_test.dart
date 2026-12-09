import 'package:flutter_test/flutter_test.dart';
import 'package:uniformes_app/modelos/alumno.dart';
import 'package:uniformes_app/modelos/pedido.dart';
import 'package:uniformes_app/modelos/prenda.dart';

// Una respuesta de ejemplo igual a la que manda el servidor (caso en que las reglas corrigen).
Map<String, dynamic> pedidoJson() => {
  'folio': '5AA4AC92',
  'estado': 'registrado',
  'creado_en': '2026-11-26T10:00:00+00:00',
  'prenda': {'id': 10, 'nombre': 'Suéter', 'descripcion': 'Suéter azul marino.', 'nivel': 'primaria', 'precio_mxn': 270.0},
  'nombre_alumno': 'Ana',
  'alumno': {'estatura_cm': 138.0},
  'talla': '14',
  'confianza': 0,
  'preferida_por_modelo': '12',
  'corregida_por_reglas': true,
  'motivo': 'el modelo prefería la talla 12 (94%), pero la talla 12 está agotada',
  'ranking': [
    {'talla': '12', 'confianza': 0.94},
    {'talla': '10', 'confianza': 1},
  ],
  'descartadas': [
    {'talla': '12', 'confianza': 0.94, 'razon': 'la talla 12 está agotada'},
  ],
};

void main() {
  group('Prenda.fromJson', () {
    test('en el listado no trae existencias', () {
      final prenda = Prenda.fromJson({
        'id': 1,
        'nombre': 'Playera polo',
        'descripcion': 'Con escudo',
        'nivel': 'preescolar',
        'precio_mxn': 150,
      });
      expect(prenda.nombre, 'Playera polo');
      expect(prenda.precioMxn, 150.0);
      expect(prenda.existencias, isEmpty);
    });

    test('en el detalle trae las existencias por talla', () {
      final prenda = Prenda.fromJson({
        ...pedidoJson()['prenda'] as Map<String, dynamic>,
        'existencias': [
          {'talla': '10', 'cantidad': 12},
          {'talla': '12', 'cantidad': 0},
        ],
      });
      expect(prenda.existencias.length, 2);
      expect(prenda.existencias[1].talla, '12');
      expect(prenda.existencias[1].cantidad, 0);
    });

    test('un campo que falta provoca un error en vez de un valor falso', () {
      expect(() => Prenda.fromJson({'id': 1}), throwsA(isA<TypeError>()));
    });
  });

  group('Pedido.fromJson', () {
    test('lee la talla, la corrección y la prenda', () {
      final pedido = Pedido.fromJson(pedidoJson());
      expect(pedido.folio, '5AA4AC92');
      expect(pedido.talla, '14');
      expect(pedido.preferidaPorModelo, '12');
      expect(pedido.corregidaPorReglas, isTrue);
      expect(pedido.prenda.nombre, 'Suéter');
      expect(pedido.nombreAlumno, 'Ana');
    });

    test('acepta números enteros donde el servidor manda decimales', () {
      final pedido = Pedido.fromJson(pedidoJson());
      expect(pedido.confianza, 0.0);
      expect(pedido.ranking[1].confianza, 1.0);
    });

    test('lee el ranking y las tallas descartadas', () {
      final pedido = Pedido.fromJson(pedidoJson());
      expect(pedido.ranking.map((r) => r.talla), ['12', '10']);
      expect(pedido.descartadas.single.razon, 'la talla 12 está agotada');
    });

    test('sin nombre, ranking ni descartadas usa valores vacíos', () {
      final json = pedidoJson()
        ..['nombre_alumno'] = null
        ..remove('ranking')
        ..remove('descartadas');
      final pedido = Pedido.fromJson(json);
      expect(pedido.nombreAlumno, '');
      expect(pedido.ranking, isEmpty);
      expect(pedido.descartadas, isEmpty);
    });
  });

  group('Recomendacion.fromJson', () {
    Map<String, dynamic> sinFolio() => pedidoJson()
      ..remove('folio')
      ..remove('estado')
      ..remove('creado_en')
      ..remove('nombre_alumno');

    test('lee la talla y la corrección aunque todavía no haya folio', () {
      final recomendacion = Recomendacion.fromJson(sinFolio());
      expect(recomendacion.talla, '14');
      expect(recomendacion.preferidaPorModelo, '12');
      expect(recomendacion.corregidaPorReglas, isTrue);
      expect(recomendacion.ranking, hasLength(2));
      expect(recomendacion.descartadas.single.talla, '12');
      expect(recomendacion, isNot(isA<Pedido>()));
    });
  });

  group('modelo de la respuesta', () {
    test('lee el modelo que mandó el servidor', () {
      expect(Pedido.fromJson({...pedidoJson(), 'modelo': 'red'}).modelo, 'red');
      expect(Recomendacion.fromJson({...pedidoJson(), 'modelo': 'bosque'}).modelo, 'bosque');
    });

    test('un pedido viejo sin modelo se toma como del árbol', () {
      expect(Pedido.fromJson(pedidoJson()).modelo, 'arbol');
    });
  });

  group('Alumno.toJson', () {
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

    test('manda los campos con los nombres que espera la API', () {
      expect(alumno.toJson(), {
        'prenda_id': 10,
        'nombre_alumno': 'Ana',
        'estatura_cm': 138,
        'peso_kg': 34,
        'edad_anios': 9.5,
        'genero': 'nina',
        'ajuste': 'normal',
        'crecimiento': 1,
        'modelo': 'arbol',
      });
    });

    test('si no se elige modelo manda el árbol; si se elige, manda esa clave', () {
      expect(alumno.toJson()['modelo'], 'arbol');
      const conBosque = Alumno(
        prendaId: 10,
        nombreAlumno: '',
        estaturaCm: 138,
        pesoKg: 34,
        edadAnios: 9.5,
        genero: 'nina',
        ajuste: 'normal',
        crecimiento: false,
        modelo: 'bosque',
      );
      expect(conBosque.toJson()['modelo'], 'bosque');
    });

    test('las claves de modelosIA son las que acepta la API', () {
      expect(modelosIA.keys, ['arbol', 'bosque', 'red']);
      expect(nombreModelo('red'), 'Red neuronal');
      expect(nombreModelo('otro'), 'otro');
    });

    test('no manda el nivel: lo toma el servidor de la prenda', () {
      expect(alumno.toJson().containsKey('nivel'), isFalse);
    });

    test('el crecimiento falso se manda como 0', () {
      const sinCrecimiento = Alumno(
        prendaId: 1,
        nombreAlumno: '',
        estaturaCm: 100,
        pesoKg: 20,
        edadAnios: 5,
        genero: 'nino',
        ajuste: 'holgado',
        crecimiento: false,
      );
      expect(sinCrecimiento.toJson()['crecimiento'], 0);
    });
  });
}
