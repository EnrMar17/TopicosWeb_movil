import 'package:flutter/material.dart';

import '../modelos/prenda.dart';
import '../servicios/api_uniformes.dart';
import '../widgets/comunes.dart';
import '../widgets/estados.dart';
import '../widgets/navegacion.dart';
import 'formulario_alumno.dart';

class PantallaDetallePrenda extends StatefulWidget {
  final int prendaId;
  // Lo que ya se conoce desde el catálogo: se muestra mientras llegan las existencias.
  final Prenda? inicial;

  const PantallaDetallePrenda({super.key, required this.prendaId, this.inicial});

  @override
  State<PantallaDetallePrenda> createState() => _PantallaDetallePrendaState();
}

class _PantallaDetallePrendaState extends State<PantallaDetallePrenda> {
  Prenda? _prenda;
  bool _cargando = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  Future<void> _cargar() async {
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final prenda = await detallePrenda(widget.prendaId);
      if (!mounted) return;
      setState(() => _prenda = prenda);
    } on ErrorApi catch (error) {
      if (!mounted) return;
      setState(() => _error = error.mensaje);
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final prenda = _prenda ?? widget.inicial;
    return Scaffold(
      appBar: AppBar(title: Text(prenda?.nombre ?? 'Prenda'), actions: const [BotonInicio()]),
      body: _error != null
          ? VistaError(mensaje: _error!, alReintentar: _cargar)
          : prenda == null
          ? const VistaCargando('Cargando prenda...')
          : AnchoMaximo(child: _detalle(prenda)),
    );
  }

  Widget _detalle(Prenda prenda) {
    final tema = Theme.of(context);
    return ListView(
      padding: const EdgeInsets.all(12),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              children: [
                CircleAvatar(radius: 32, child: Icon(iconoPrenda(prenda.nombre), size: 32)),
                const SizedBox(height: 12),
                Text(prenda.nombre, style: tema.textTheme.headlineSmall),
                const SizedBox(height: 4),
                Text(prenda.descripcion, textAlign: TextAlign.center),
              ],
            ),
          ),
        ),
        Seccion(
          titulo: 'Datos de la prenda',
          icono: Icons.info_outline,
          children: [
            FilaDato('Nivel', nombreNivel(prenda.nivel)),
            FilaDato('Precio', '${precio(prenda.precioMxn)} MXN'),
          ],
        ),
        Seccion(
          titulo: 'Existencias por talla',
          icono: Icons.straighten,
          children: [
            if (_cargando) const LinearProgressIndicator() else TallasDisponibles(prenda.existencias),
          ],
        ),
        const SizedBox(height: 12),
        FilledButton.icon(
          icon: const Icon(Icons.straighten),
          label: const Text('Calcular la talla del alumno'),
          onPressed: () => Navigator.push(
            context,
            MaterialPageRoute(builder: (_) => PantallaFormularioAlumno(prenda: prenda)),
          ),
        ),
      ],
    );
  }
}
