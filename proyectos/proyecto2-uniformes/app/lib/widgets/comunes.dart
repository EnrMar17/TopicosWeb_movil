import 'package:flutter/material.dart';

import '../modelos/prenda.dart';

const azulUniforme = Color(0xFF1F3A68);
const ambarUniforme = Color(0xFFFFD56B);

// Fondo azul de los bloques destacados.
const degradadoPrincipal = BoxDecoration(
  gradient: LinearGradient(
    colors: [azulUniforme, Color(0xFF3A63A8)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  ),
  borderRadius: BorderRadius.all(Radius.circular(18)),
);

const niveles = {
  'preescolar': 'Preescolar',
  'primaria': 'Primaria',
  'secundaria': 'Secundaria',
  'preparatoria': 'Preparatoria',
};

String nombreNivel(String nivel) => niveles[nivel] ?? nivel;

String precio(double valor) => '\$${valor.toStringAsFixed(2)}';

IconData iconoPrenda(String nombre) {
  final texto = nombre.toLowerCase();
  if (texto.contains('playera')) return Icons.checkroom;
  if (texto.contains('suéter')) return Icons.ac_unit;
  if (texto.contains('falda')) return Icons.woman;
  if (texto.contains('deportivo')) return Icons.directions_run;
  return Icons.dry_cleaning;
}

// En pantallas anchas (web) el contenido se centra en lugar de estirarse.
class AnchoMaximo extends StatelessWidget {
  final Widget child;

  const AnchoMaximo({super.key, required this.child});

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.topCenter,
      child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 640), child: child),
    );
  }
}

// Tarjeta con título, para agrupar datos relacionados.
class Seccion extends StatelessWidget {
  final String titulo;
  final IconData icono;
  final List<Widget> children;

  const Seccion({super.key, required this.titulo, required this.icono, required this.children});

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Icon(icono, size: 20, color: tema.colorScheme.primary),
                const SizedBox(width: 8),
                Expanded(child: Text(titulo, style: tema.textTheme.titleMedium)),
              ],
            ),
            const SizedBox(height: 12),
            ...children,
          ],
        ),
      ),
    );
  }
}

// Una etiqueta a la izquierda y su valor a la derecha.
class FilaDato extends StatelessWidget {
  final String etiqueta;
  final String valor;

  const FilaDato(this.etiqueta, this.valor, {super.key});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Text(etiqueta),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              valor,
              textAlign: TextAlign.right,
              style: const TextStyle(fontWeight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }
}

// Tallas en verde si hay piezas y en rojo si están agotadas.
class TallasDisponibles extends StatelessWidget {
  final List<Existencia> existencias;
  // Talla que se quiere resaltar (la recomendada en el chat).
  final String? destacada;

  const TallasDisponibles(this.existencias, {super.key, this.destacada});

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: [
        for (final e in existencias)
          Container(
            width: 72,
            padding: const EdgeInsets.symmetric(vertical: 8),
            decoration: BoxDecoration(
              color: e.cantidad > 0 ? const Color(0xFFE3F4E6) : const Color(0xFFFBE4E4),
              borderRadius: BorderRadius.circular(10),
              border: Border.all(
                color: e.talla == destacada
                    ? Theme.of(context).colorScheme.primary
                    : e.cantidad > 0
                    ? const Color(0xFF2E7D32)
                    : const Color(0xFFC62828),
                width: e.talla == destacada ? 3 : 1,
              ),
            ),
            child: Column(
              children: [
                Text(e.talla, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                Text(e.cantidad > 0 ? '${e.cantidad} pzas' : 'Agotada', style: const TextStyle(fontSize: 12)),
              ],
            ),
          ),
      ],
    );
  }
}
