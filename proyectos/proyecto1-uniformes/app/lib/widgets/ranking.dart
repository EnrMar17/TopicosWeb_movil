import 'package:flutter/material.dart';

import '../modelos/pedido.dart';
import 'comunes.dart';

// Todo lo que se dibuja aquí ya viene resuelto por el servidor: no se recalcula nada.

String porcentaje(double confianza) => '${(confianza * 100).toStringAsFixed(0)} %';

const _verde = Color(0xFF2E7D32);

class _Fila {
  final String talla;
  final double confianza;
  final bool elegida;
  final String? razonDescarte;

  const _Fila(this.talla, this.confianza, this.elegida, this.razonDescarte);
}

// Las tallas que propuso el modelo (y las que revisaron las reglas), con su barra y su resultado.
class RankingTallas extends StatelessWidget {
  final Recomendacion pedido;

  const RankingTallas(this.pedido, {super.key});

  List<_Fila> _filas() {
    final descartes = {for (final d in pedido.descartadas) d.talla: d};
    final confianzas = {
      for (final item in pedido.ranking) item.talla: item.confianza,
      for (final d in pedido.descartadas) d.talla: d.confianza,
    };
    // La talla elegida puede no estar en el ranking (0 % del modelo): se agrega al final.
    confianzas.putIfAbsent(pedido.talla, () => pedido.confianza);
    return [
      for (final entrada in confianzas.entries)
        _Fila(entrada.key, entrada.value, entrada.key == pedido.talla, descartes[entrada.key]?.razon),
    ];
  }

  @override
  Widget build(BuildContext context) {
    return Seccion(
      titulo: 'Ranking de tallas',
      icono: Icons.leaderboard_outlined,
      children: [for (final fila in _filas()) _RenglonRanking(fila)],
    );
  }
}

class _RenglonRanking extends StatelessWidget {
  final _Fila fila;

  const _RenglonRanking(this.fila);

  @override
  Widget build(BuildContext context) {
    final colores = Theme.of(context).colorScheme;
    final descartada = fila.razonDescarte != null;
    final color = fila.elegida
        ? _verde
        : descartada
        ? colores.error
        : colores.outline;
    final estado = fila.elegida
        ? 'Elegida'
        : descartada
        ? 'Descartada: ${fila.razonDescarte}'
        : 'Alternativa del modelo';

    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: fila.elegida ? const Color(0xFFEFF8F0) : null,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: fila.elegida ? _verde : colores.outlineVariant),
      ),
      child: Row(
        children: [
          CircleAvatar(
            backgroundColor: color,
            foregroundColor: Colors.white,
            child: Text(fila.talla, style: const TextStyle(fontWeight: FontWeight.bold)),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // La barra crece al abrir la pantalla.
                TweenAnimationBuilder<double>(
                  tween: Tween(begin: 0, end: fila.confianza),
                  duration: const Duration(milliseconds: 700),
                  curve: Curves.easeOutCubic,
                  builder: (context, valor, _) => LinearProgressIndicator(
                    value: valor,
                    minHeight: 9,
                    color: color,
                    backgroundColor: const Color(0xFFE6E9F0),
                    borderRadius: BorderRadius.circular(9),
                  ),
                ),
                const SizedBox(height: 5),
                Text(estado, style: TextStyle(fontSize: 12.5, color: color)),
              ],
            ),
          ),
          SizedBox(
            width: 52,
            child: Text(
              porcentaje(fila.confianza),
              textAlign: TextAlign.right,
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
          ),
        ],
      ),
    );
  }
}

// Sección que se abre y se cierra con el camino que siguió la decisión.
class ProcesoDecision extends StatelessWidget {
  final Recomendacion pedido;

  const ProcesoDecision(this.pedido, {super.key});

  @override
  Widget build(BuildContext context) {
    final preferida = pedido.preferidaPorModelo;
    final pasos = [
      ('El modelo analizó las medidas', 'Su primera opción fue la talla $preferida.'),
      (
        'Las reglas de la tienda la revisaron',
        pedido.descartadas.isEmpty
            ? 'La talla $preferida se puede vender, así que se aceptó.'
            : pedido.descartadas.map((d) => 'Talla ${d.talla}: ${d.razon}.').join('\n'),
      ),
      if (pedido case Pedido(:final folio))
        ('Se registró el pedido', 'Talla ${pedido.talla} con el folio $folio.')
      else
        ('Falta registrar el pedido', 'Presiona «Registrar pedido» para guardarlo y obtener el folio.'),
    ];
    return Card(
      clipBehavior: Clip.antiAlias,
      child: ExpansionTile(
        shape: const Border(),
        leading: const Icon(Icons.account_tree_outlined),
        title: const Text('Cómo se decidió'),
        children: [
          for (final (indice, paso) in pasos.indexed)
            ListTile(
              leading: CircleAvatar(radius: 13, child: Text('${indice + 1}')),
              title: Text(paso.$1),
              subtitle: Text(paso.$2),
            ),
        ],
      ),
    );
  }
}
