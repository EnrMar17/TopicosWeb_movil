import 'package:flutter/material.dart';

import 'comunes.dart';

// Piezas visuales del chat.

// El servidor cita sus documentos como «(Fuente: X, vigente desde AAAA-MM-DD.)».
final _fuente = RegExp(r'\s*\(Fuente: ([^,]+), vigente desde ([\d-]+)\.\)');

class AvatarAsistente extends StatelessWidget {
  final double radio;

  const AvatarAsistente({super.key, this.radio = 17});

  @override
  Widget build(BuildContext context) {
    return CircleAvatar(
      radius: radio,
      backgroundColor: ambarUniforme,
      child: Icon(Icons.support_agent, size: radio * 1.25, color: azulUniforme),
    );
  }
}

class Burbuja extends StatelessWidget {
  final String texto;
  final bool delComprador;
  final bool esError;

  const Burbuja({super.key, required this.texto, required this.delComprador, this.esError = false});

  @override
  Widget build(BuildContext context) {
    final colores = Theme.of(context).colorScheme;
    final fuentes = _fuente.allMatches(texto).toList();
    const grande = Radius.circular(18);
    const chico = Radius.circular(4);

    return Container(
      margin: const EdgeInsets.symmetric(vertical: 4),
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
      decoration: BoxDecoration(
        color: esError
            ? colores.errorContainer
            : delComprador
            ? azulUniforme
            : Colors.white,
        borderRadius: BorderRadius.only(
          topLeft: delComprador ? grande : chico,
          topRight: delComprador ? chico : grande,
          bottomLeft: grande,
          bottomRight: grande,
        ),
        boxShadow: const [BoxShadow(color: Color(0x14000000), blurRadius: 6, offset: Offset(0, 2))],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SelectableText(
            texto.replaceAll(_fuente, ''),
            style: TextStyle(height: 1.35, color: delComprador ? Colors.white : const Color(0xFF1B1F2A)),
          ),
          for (final cita in fuentes)
            Container(
              margin: const EdgeInsets.only(top: 8),
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
              decoration: BoxDecoration(
                color: const Color(0xFFEEF1F8),
                borderRadius: BorderRadius.circular(20),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.description_outlined, size: 15, color: azulUniforme),
                  const SizedBox(width: 6),
                  Flexible(
                    child: Text(
                      '${cita.group(1)} · vigente desde ${cita.group(2)}',
                      style: const TextStyle(fontSize: 12, color: azulUniforme),
                    ),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }
}

// Tres puntos que laten mientras el servidor responde.
class Escribiendo extends StatefulWidget {
  const Escribiendo({super.key});

  @override
  State<Escribiendo> createState() => _EscribiendoState();
}

class _EscribiendoState extends State<Escribiendo> with SingleTickerProviderStateMixin {
  late final AnimationController _animacion = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 900),
  )..repeat();

  @override
  void dispose() {
    _animacion.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        const AvatarAsistente(),
        const SizedBox(width: 8),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
          decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(18)),
          child: AnimatedBuilder(
            animation: _animacion,
            builder: (context, _) => Row(
              children: [
                for (var i = 0; i < 3; i++)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 2),
                    child: Opacity(
                      // Cada punto va un tercio de vuelta detrás del anterior.
                      opacity: 0.25 + 0.75 * (1 - ((_animacion.value - i / 3) % 1)),
                      child: const CircleAvatar(radius: 4, backgroundColor: azulUniforme),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
