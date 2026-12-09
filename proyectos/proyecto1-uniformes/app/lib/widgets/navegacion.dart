import 'package:flutter/material.dart';

// Regresa a la primera pantalla (el catálogo) desde cualquier punto de la app.
void irAlInicio(BuildContext context) => Navigator.popUntil(context, (ruta) => ruta.isFirst);

// Botón de la barra superior; el catálogo no lo necesita y el comprobante tiene «Ir al inicio».
class BotonInicio extends StatelessWidget {
  const BotonInicio({super.key});

  @override
  Widget build(BuildContext context) {
    return IconButton(
      tooltip: 'Volver al inicio',
      icon: const Icon(Icons.home_outlined),
      onPressed: () => irAlInicio(context),
    );
  }
}
