import 'package:flutter/material.dart';

import '../servicios/api_uniformes.dart';
import '../widgets/comunes.dart';
import '../widgets/navegacion.dart';
import 'resultado_recomendacion.dart';

class PantallaConsultarFolio extends StatefulWidget {
  const PantallaConsultarFolio({super.key});

  @override
  State<PantallaConsultarFolio> createState() => _PantallaConsultarFolioState();
}

class _PantallaConsultarFolioState extends State<PantallaConsultarFolio> {
  final _folio = TextEditingController();
  bool _buscando = false;
  String? _error;

  @override
  void dispose() {
    _folio.dispose();
    super.dispose();
  }

  Future<void> _buscar() async {
    final texto = _folio.text.trim();
    if (texto.isEmpty) {
      setState(() => _error = 'Escribe un folio');
      return;
    }
    setState(() {
      _buscando = true;
      _error = null;
    });
    try {
      final pedido = await consultarFolio(texto);
      if (!mounted) return;
      Navigator.push(context, MaterialPageRoute(builder: (_) => PantallaResultado(resultado: pedido)));
    } on ErrorApi catch (error) {
      if (!mounted) return;
      setState(() => _error = error.mensaje);
    } finally {
      if (mounted) setState(() => _buscando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Consultar folio'), actions: const [BotonInicio()]),
      body: AnchoMaximo(
        child: ListView(
          padding: const EdgeInsets.all(12),
          children: [
            Seccion(
              titulo: 'Busca tu pedido',
              icono: Icons.receipt_long,
              children: [
                TextField(
                  controller: _folio,
                  textCapitalization: TextCapitalization.characters,
                  onSubmitted: (_) => _buscar(),
                  decoration: InputDecoration(
                    labelText: 'Folio (8 caracteres)',
                    errorText: _error,
                    errorMaxLines: 3,
                  ),
                ),
                const SizedBox(height: 16),
                FilledButton.icon(
                  onPressed: _buscando ? null : _buscar,
                  icon: _buscando
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.search),
                  label: const Text('Buscar'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
