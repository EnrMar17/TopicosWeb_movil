import 'package:flutter/material.dart';

import '../modelos/pedido.dart';
import '../modelos/prenda.dart';
import '../modelos/respuesta_asistente.dart';
import 'comunes.dart';

// Las tarjetas que acompañan una respuesta del asistente.

class TarjetaTalla extends StatelessWidget {
  final FichaTalla ficha;
  final VoidCallback alAbrir;

  const TarjetaTalla(this.ficha, {super.key, required this.alAbrir});

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    final talla = ficha.talla;
    return Seccion(
      titulo: '${ficha.prenda} · ${nombreNivel(ficha.nivel)} · ${precio(ficha.precioMxn)}',
      icono: iconoPrenda(ficha.prenda),
      children: [
        if (talla != null) ...[
          Text('Talla sugerida', textAlign: TextAlign.center, style: tema.textTheme.labelLarge),
          Text(
            talla,
            textAlign: TextAlign.center,
            style: tema.textTheme.displayMedium?.copyWith(color: tema.colorScheme.primary),
          ),
          Text(ficha.motivo ?? '', textAlign: TextAlign.center),
          const SizedBox(height: 8),
          Text('Calculada con ${ficha.datos}.', style: tema.textTheme.bodySmall),
          const Divider(height: 24),
        ],
        TallasDisponibles(ficha.existencias, destacada: talla),
        const SizedBox(height: 12),
        FilledButton.tonal(
          onPressed: alAbrir,
          child: Text(talla == null ? 'Ver la prenda' : 'Ver la prenda y registrar'),
        ),
      ],
    );
  }
}

class TarjetaPedido extends StatelessWidget {
  final Pedido pedido;
  final VoidCallback alAbrir;

  const TarjetaPedido(this.pedido, {super.key, required this.alAbrir});

  @override
  Widget build(BuildContext context) {
    return Seccion(
      titulo: 'Pedido ${pedido.folio}',
      icono: Icons.receipt_long,
      children: [
        FilaDato('Prenda', '${pedido.prenda.nombre} · ${nombreNivel(pedido.prenda.nivel)}'),
        FilaDato(
          'Talla',
          pedido.corregidaPorReglas ? '${pedido.talla} (elegida por las reglas)' : pedido.talla,
        ),
        FilaDato('Estado', pedido.estado),
        const SizedBox(height: 8),
        FilledButton.tonal(onPressed: alAbrir, child: const Text('Ver detalle')),
      ],
    );
  }
}

class TarjetaProducto extends StatelessWidget {
  final Prenda prenda;
  final VoidCallback alAbrir;

  const TarjetaProducto(this.prenda, {super.key, required this.alAbrir});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: ListTile(
        leading: Icon(iconoPrenda(prenda.nombre)),
        title: Text(prenda.nombre),
        subtitle: Text(nombreNivel(prenda.nivel)),
        trailing: Text(precio(prenda.precioMxn)),
        onTap: alAbrir,
      ),
    );
  }
}
