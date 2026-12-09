import 'package:flutter/material.dart';

import '../modelos/prenda.dart';
import '../servicios/api_uniformes.dart';
import '../widgets/comunes.dart';
import '../widgets/estados.dart';
import 'chat_asistente.dart';
import 'consultar_folio.dart';
import 'detalle_prenda.dart';

class PantallaCatalogo extends StatefulWidget {
  const PantallaCatalogo({super.key});

  @override
  State<PantallaCatalogo> createState() => _PantallaCatalogoState();
}

class _PantallaCatalogoState extends State<PantallaCatalogo> {
  final _busqueda = TextEditingController();
  List<Prenda> _prendas = [];
  // Vacío significa "todos los niveles".
  String _nivel = '';
  // Para ignorar respuestas de búsquedas anteriores.
  int _consulta = 0;
  bool _cargando = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  @override
  void dispose() {
    _busqueda.dispose();
    super.dispose();
  }

  Future<void> _cargar() async {
    final consulta = ++_consulta;
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final prendas = await listarPrendas(texto: _busqueda.text.trim(), nivel: _nivel);
      if (!mounted || consulta != _consulta) return;
      setState(() => _prendas = prendas);
    } on ErrorApi catch (error) {
      if (!mounted || consulta != _consulta) return;
      setState(() => _error = error.mensaje);
    } finally {
      if (mounted && consulta == _consulta) setState(() => _cargando = false);
    }
  }

  void _abrir(Widget pantalla) {
    Navigator.push(context, MaterialPageRoute(builder: (_) => pantalla));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Uniformes escolares'),
        actions: [
          IconButton(
            tooltip: 'Consultar folio',
            icon: const Icon(Icons.receipt_long),
            onPressed: () => _abrir(const PantallaConsultarFolio()),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        backgroundColor: ambarUniforme,
        foregroundColor: azulUniforme,
        onPressed: () => _abrir(const PantallaChatAsistente()),
        icon: const Icon(Icons.support_agent),
        label: const Text('Asistente'),
      ),
      body: AnchoMaximo(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(12, 12, 12, 8),
              child: TextField(
                controller: _busqueda,
                textInputAction: TextInputAction.search,
                onSubmitted: (_) => _cargar(),
                // Solo redibuja para mostrar u ocultar el botón de limpiar.
                onChanged: (_) => setState(() {}),
                decoration: InputDecoration(
                  hintText: 'Buscar prenda (polo, pants, falda...)',
                  prefixIcon: const Icon(Icons.search),
                  suffixIcon: _busqueda.text.isEmpty
                      ? null
                      : IconButton(
                          tooltip: 'Limpiar búsqueda',
                          icon: const Icon(Icons.close),
                          onPressed: () {
                            _busqueda.clear();
                            _cargar();
                          },
                        ),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12),
              child: SizedBox(
                width: double.infinity,
                child: Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    for (final opcion in {'': 'Todos', ...niveles}.entries)
                      ChoiceChip(
                        label: Text(opcion.value),
                        selected: _nivel == opcion.key,
                        onSelected: (_) {
                          _nivel = opcion.key;
                          _cargar();
                        },
                      ),
                  ],
                ),
              ),
            ),
            SizedBox(
              height: 8,
              child: _cargando && _prendas.isNotEmpty ? const LinearProgressIndicator() : null,
            ),
            Expanded(child: _contenido()),
          ],
        ),
      ),
    );
  }

  Widget _contenido() {
    // La lista anterior se queda a la vista mientras llega la nueva.
    if (_cargando && _prendas.isEmpty) return const VistaCargando('Cargando catálogo...');
    if (_error != null) return VistaError(mensaje: _error!, alReintentar: _cargar);
    if (_prendas.isEmpty) return const VistaVacia('No hay prendas con esa búsqueda.');
    return ListView.builder(
      padding: const EdgeInsets.fromLTRB(12, 0, 12, 88),
      itemCount: _prendas.length + 1,
      itemBuilder: (context, indice) {
        if (indice == 0) return _portada();
        final prenda = _prendas[indice - 1];
        return Card(
          clipBehavior: Clip.antiAlias,
          child: ListTile(
            contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 4),
            leading: CircleAvatar(child: Icon(iconoPrenda(prenda.nombre))),
            title: Text(prenda.nombre, style: const TextStyle(fontWeight: FontWeight.w600)),
            subtitle: Text(nombreNivel(prenda.nivel)),
            trailing: Text(precio(prenda.precioMxn), style: Theme.of(context).textTheme.titleMedium),
            onTap: () => _abrir(PantallaDetallePrenda(prendaId: prenda.id, inicial: prenda)),
          ),
        );
      },
    );
  }

  Widget _portada() {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(18),
      decoration: degradadoPrincipal,
      child: const Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Encuentra la talla correcta',
                  style: TextStyle(color: Colors.white, fontSize: 19, fontWeight: FontWeight.w700),
                ),
                SizedBox(height: 4),
                Text(
                  'Elige una prenda y escribe las medidas del alumno.',
                  style: TextStyle(color: Colors.white70),
                ),
              ],
            ),
          ),
          SizedBox(width: 12),
          Icon(Icons.school, size: 46, color: ambarUniforme),
        ],
      ),
    );
  }
}
