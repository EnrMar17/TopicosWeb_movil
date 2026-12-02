import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../modelos/alumno.dart';
import '../modelos/pedido.dart';
import '../servicios/api_uniformes.dart';
import '../widgets/comunes.dart';
import '../widgets/navegacion.dart';
import '../widgets/ranking.dart';

// Muestra lo que el servidor ya resolvió: la app no recalcula nada.
// Si `resultado` es una recomendación (sin folio) ofrece registrarla; si es un pedido, muestra su folio.
class PantallaResultado extends StatefulWidget {
  final Recomendacion resultado;
  // Los datos del formulario: hacen falta para registrar la recomendación.
  final Alumno? alumno;

  const PantallaResultado({super.key, required this.resultado, this.alumno});

  @override
  State<PantallaResultado> createState() => _PantallaResultadoState();
}

class _PantallaResultadoState extends State<PantallaResultado> {
  bool _registrando = false;
  String? _error;

  Future<void> _registrar() async {
    final alumno = widget.alumno;
    if (alumno == null || _registrando) return;
    setState(() {
      _registrando = true;
      _error = null;
    });
    try {
      final pedido = await registrarPedido(alumno);
      if (!mounted) return;
      Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => PantallaResultado(resultado: pedido)));
    } on ErrorApi catch (error) {
      if (!mounted) return;
      setState(() {
        _registrando = false;
        _error = error.mensaje;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final resultado = widget.resultado;
    final colores = Theme.of(context).colorScheme;
    final corregida = resultado.corregidaPorReglas;
    final motivo = resultado.motivo.isEmpty
        ? ''
        : '${resultado.motivo[0].toUpperCase()}${resultado.motivo.substring(1)}.';
    final registrado = resultado is Pedido;
    return Scaffold(
      appBar: AppBar(title: const Text('Recomendación'), actions: const [BotonInicio()]),
      body: AnchoMaximo(
        child: ListView(
          padding: const EdgeInsets.all(12),
          children: [
            _TallaDestacada(resultado),
            if (resultado case Pedido pedido) _Folio(pedido) else _SinRegistrar(error: _error),
            Card(
              color: corregida ? colores.tertiaryContainer : null,
              child: ListTile(
                leading: Icon(corregida ? Icons.rule : Icons.check_circle_outline),
                title: Text(
                  corregida ? 'Las reglas corrigieron al modelo' : 'Las reglas aceptaron la talla del modelo',
                ),
                subtitle: Text(motivo),
              ),
            ),
            RankingTallas(resultado),
            ProcesoDecision(resultado),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _registrando ? null : () => Navigator.pop(context),
                    icon: const Icon(Icons.arrow_back),
                    label: const Text('Regresar'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: registrado || widget.alumno == null
                      ? FilledButton.icon(
                          onPressed: () => irAlInicio(context),
                          icon: const Icon(Icons.home),
                          label: const Text('Ir al inicio'),
                        )
                      : FilledButton.icon(
                          onPressed: _registrando ? null : _registrar,
                          icon: _registrando
                              ? const SizedBox(
                                  height: 20,
                                  width: 20,
                                  child: CircularProgressIndicator(strokeWidth: 2),
                                )
                              : const Icon(Icons.check),
                          label: const Text('Registrar pedido'),
                        ),
                ),
              ],
            ),
            const SizedBox(height: 12),
          ],
        ),
      ),
    );
  }
}

class _TallaDestacada extends StatelessWidget {
  final Recomendacion pedido;

  const _TallaDestacada(this.pedido);

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 5),
      padding: const EdgeInsets.all(20),
      decoration: degradadoPrincipal,
      child: DefaultTextStyle.merge(
        style: const TextStyle(color: Colors.white),
        textAlign: TextAlign.center,
        child: Column(
          children: [
            const Text('Talla recomendada'),
            const SizedBox(height: 8),
            // La talla aparece creciendo.
            TweenAnimationBuilder<double>(
              tween: Tween(begin: 0.6, end: 1),
              duration: const Duration(milliseconds: 450),
              curve: Curves.easeOutBack,
              builder: (context, escala, hijo) => Transform.scale(scale: escala, child: hijo),
              child: CircleAvatar(
                radius: 48,
                backgroundColor: Colors.white,
                child: Text(
                  pedido.talla,
                  style: const TextStyle(fontSize: 44, fontWeight: FontWeight.bold, color: azulUniforme),
                ),
              ),
            ),
            const SizedBox(height: 10),
            Text(
              '${pedido.prenda.nombre} · ${nombreNivel(pedido.prenda.nivel)} · ${precio(pedido.prenda.precioMxn)}',
              style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 4),
            Text(
              pedido.corregidaPorReglas
                  ? 'Talla elegida por las reglas de la tienda'
                  : 'Confianza del modelo en esta talla: ${porcentaje(pedido.confianza)}',
            ),
          ],
        ),
      ),
    );
  }
}

// Todavía no hay folio: la talla se ve, pero el pedido no existe hasta que se registre.
class _SinRegistrar extends StatelessWidget {
  final String? error;

  const _SinRegistrar({this.error});

  @override
  Widget build(BuildContext context) {
    final colores = Theme.of(context).colorScheme;
    return Seccion(
      titulo: 'Pedido sin registrar',
      icono: Icons.pending_actions,
      children: [
        const Text('Revisa la talla. Al registrar el pedido se guarda y se genera tu folio.'),
        if (error != null) ...[
          const SizedBox(height: 8),
          Text(error!, style: TextStyle(color: colores.error, fontWeight: FontWeight.w600)),
        ],
      ],
    );
  }
}

class _Folio extends StatelessWidget {
  final Pedido pedido;

  const _Folio(this.pedido);

  Future<void> _copiar(BuildContext context) async {
    await Clipboard.setData(ClipboardData(text: pedido.folio));
    if (!context.mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Folio copiado')));
  }

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    return Seccion(
      titulo: 'Pedido registrado',
      icono: Icons.receipt_long,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Flexible(
              child: SelectableText(
                'Folio: ${pedido.folio}',
                style: tema.textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700),
              ),
            ),
            IconButton(
              tooltip: 'Copiar folio',
              icon: const Icon(Icons.copy),
              onPressed: () => _copiar(context),
            ),
          ],
        ),
        FilaDato('Estado', pedido.estado),
        if (pedido.nombreAlumno.isNotEmpty) FilaDato('Alumno', pedido.nombreAlumno),
      ],
    );
  }
}
