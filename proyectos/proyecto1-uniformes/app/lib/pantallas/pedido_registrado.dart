import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../modelos/alumno.dart';
import '../modelos/pedido.dart';
import '../widgets/comunes.dart';
import '../widgets/navegacion.dart';
import 'resultado_recomendacion.dart';

// Comprobante que se muestra justo después de registrar el pedido.
class PantallaPedidoRegistrado extends StatelessWidget {
  final Pedido pedido;

  const PantallaPedidoRegistrado({super.key, required this.pedido});

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    final prenda = pedido.prenda;
    return Scaffold(
      appBar: AppBar(title: const Text('Pedido registrado'), automaticallyImplyLeading: false),
      body: AnchoMaximo(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            const SizedBox(height: 8),
            Icon(Icons.check_circle, size: 64, color: tema.colorScheme.primary),
            const SizedBox(height: 8),
            Text('Tu pedido quedó registrado', textAlign: TextAlign.center, style: tema.textTheme.titleLarge),
            const SizedBox(height: 4),
            const Text('Guarda el folio para consultarlo después.', textAlign: TextAlign.center),
            const SizedBox(height: 16),
            FolioCopiable(pedido.folio),
            const SizedBox(height: 8),
            Seccion(
              titulo: 'Resumen',
              icono: Icons.receipt_long,
              children: [
                FilaDato('Prenda', '${prenda.nombre} · ${nombreNivel(prenda.nivel)}'),
                FilaDato('Talla', pedido.corregidaPorReglas ? '${pedido.talla} (elegida por las reglas)' : pedido.talla),
                FilaDato('Precio', precio(prenda.precioMxn)),
                if (pedido.nombreAlumno.isNotEmpty) FilaDato('Alumno', pedido.nombreAlumno),
                FilaDato('Modelo', nombreModelo(pedido.modelo)),
                FilaDato('Estado', pedido.estado),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () => Navigator.push(
                      context,
                      MaterialPageRoute(builder: (_) => PantallaResultado(resultado: pedido)),
                    ),
                    icon: const Icon(Icons.account_tree_outlined),
                    label: const Text('Cómo se decidió'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: FilledButton.icon(
                    onPressed: () => irAlInicio(context),
                    icon: const Icon(Icons.home),
                    label: const Text('Ir al inicio'),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

// Folio grande con botón para copiarlo.
class FolioCopiable extends StatelessWidget {
  final String folio;

  const FolioCopiable(this.folio, {super.key});

  Future<void> _copiar(BuildContext context) async {
    await Clipboard.setData(ClipboardData(text: folio));
    if (!context.mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Folio copiado')));
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
      decoration: BoxDecoration(color: ambarUniforme, borderRadius: BorderRadius.circular(14)),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Flexible(
            child: SelectableText(
              'Folio: $folio',
              style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                fontWeight: FontWeight.w700,
                color: azulUniforme,
              ),
            ),
          ),
          IconButton(
            tooltip: 'Copiar folio',
            icon: const Icon(Icons.copy, color: azulUniforme),
            onPressed: () => _copiar(context),
          ),
        ],
      ),
    );
  }
}
