import 'package:flutter/material.dart';

import '../modelos/alumno.dart';
import '../modelos/prenda.dart';
import '../servicios/api_uniformes.dart';
import '../widgets/comunes.dart';
import '../widgets/navegacion.dart';
import 'resultado_recomendacion.dart';

const _generos = {'nino': 'Niño', 'nina': 'Niña'};
const _ajustes = {'ajustado': 'Ajustado', 'normal': 'Normal', 'holgado': 'Holgado'};

class PantallaFormularioAlumno extends StatefulWidget {
  final Prenda prenda;

  const PantallaFormularioAlumno({super.key, required this.prenda});

  @override
  State<PantallaFormularioAlumno> createState() => _PantallaFormularioAlumnoState();
}

class _PantallaFormularioAlumnoState extends State<PantallaFormularioAlumno> {
  final _clave = GlobalKey<FormState>();
  final _nombre = TextEditingController();
  final _estatura = TextEditingController();
  final _peso = TextEditingController();
  final _edad = TextEditingController();

  String _genero = 'nino';
  String _ajuste = 'normal';
  bool _crecimiento = false;
  String _modelo = 'arbol';
  bool _enviando = false;
  String? _error;

  @override
  void dispose() {
    for (final control in [_nombre, _estatura, _peso, _edad]) {
      control.dispose();
    }
    super.dispose();
  }

  double _numero(TextEditingController control) => double.parse(control.text.trim().replaceAll(',', '.'));

  String? _validarNumero(String? texto, double minimo, double maximo, String unidad) {
    final valor = double.tryParse((texto ?? '').trim().replaceAll(',', '.'));
    if (valor == null) return 'Escribe un número';
    if (valor < minimo || valor > maximo) {
      return 'Debe estar entre ${minimo.toStringAsFixed(0)} y ${maximo.toStringAsFixed(0)} $unidad';
    }
    return null;
  }

  Future<void> _enviar() async {
    if (!_clave.currentState!.validate()) return;
    setState(() {
      _enviando = true;
      _error = null;
    });
    final alumno = Alumno(
      prendaId: widget.prenda.id,
      nombreAlumno: _nombre.text.trim(),
      estaturaCm: _numero(_estatura),
      pesoKg: _numero(_peso),
      edadAnios: _numero(_edad),
      genero: _genero,
      ajuste: _ajuste,
      crecimiento: _crecimiento,
      modelo: _modelo,
    );
    try {
      final recomendacion = await pedirRecomendacion(alumno);
      if (!mounted) return;
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => PantallaResultado(resultado: recomendacion, alumno: alumno)),
      );
    } on ErrorApi catch (error) {
      if (!mounted) return;
      setState(() => _error = error.mensaje);
    } finally {
      if (mounted) setState(() => _enviando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Datos del alumno'), actions: const [BotonInicio()]),
      body: Form(
        key: _clave,
        // Al corregir cualquier dato desaparece el aviso anterior.
        onChanged: () {
          if (_error != null) setState(() => _error = null);
        },
        // Con SingleChildScrollView se validan también los campos fuera de pantalla.
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(12),
          child: AnchoMaximo(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Card(
                  child: ListTile(
                    leading: CircleAvatar(child: Icon(iconoPrenda(widget.prenda.nombre))),
                    title: Text(widget.prenda.nombre),
                    subtitle: Text(nombreNivel(widget.prenda.nivel)),
                    trailing: Text(precio(widget.prenda.precioMxn)),
                  ),
                ),
                Seccion(
                  titulo: 'Alumno',
                  icono: Icons.person_outline,
                  children: [
                    TextFormField(
                      controller: _nombre,
                      decoration: const InputDecoration(labelText: 'Nombre del alumno (opcional)'),
                    ),
                    const SizedBox(height: 12),
                    _opciones(_generos, _genero, (valor) => _genero = valor),
                  ],
                ),
                Seccion(
                  titulo: 'Medidas',
                  icono: Icons.straighten,
                  children: [
                    _campoNumero(_estatura, 'Estatura', 60, 220, 'cm'),
                    const SizedBox(height: 12),
                    _campoNumero(_peso, 'Peso', 8, 200, 'kg'),
                    const SizedBox(height: 12),
                    _campoNumero(_edad, 'Edad', 2, 25, 'años'),
                  ],
                ),
                Seccion(
                  titulo: 'Cómo prefiere que le quede',
                  icono: Icons.tune,
                  children: [
                    _opciones(_ajustes, _ajuste, (valor) => _ajuste = valor),
                    SwitchListTile(
                      contentPadding: EdgeInsets.zero,
                      title: const Text('Dejar espacio para que crezca'),
                      value: _crecimiento,
                      onChanged: (valor) => setState(() {
                        _crecimiento = valor;
                        _error = null;
                      }),
                    ),
                  ],
                ),
                Seccion(
                  titulo: 'Modelo de IA',
                  icono: Icons.psychology_outlined,
                  children: [
                    _opciones(modelosIA, _modelo, (valor) => _modelo = valor),
                    const SizedBox(height: 8),
                    const Text(
                      'Las reglas de la tienda son las mismas con los tres. '
                      'El árbol es el predeterminado porque fue el más exacto.',
                    ),
                  ],
                ),
                if (_error != null) _aviso(_error!),
                const SizedBox(height: 12),
                FilledButton.icon(
                  onPressed: _enviando ? null : _enviar,
                  icon: _enviando
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.visibility_outlined),
                  label: const Text('Ver recomendación'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  // Aviso de error con botones para regresar.
  Widget _aviso(String mensaje) {
    final colores = Theme.of(context).colorScheme;
    return Card(
      color: colores.errorContainer,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.error_outline, color: colores.error),
                const SizedBox(width: 10),
                Expanded(child: Text(mensaje)),
              ],
            ),
            const SizedBox(height: 10),
            Wrap(
              alignment: WrapAlignment.end,
              spacing: 8,
              children: [
                TextButton.icon(
                  onPressed: () => Navigator.pop(context),
                  icon: const Icon(Icons.arrow_back),
                  label: const Text('Volver a la prenda'),
                ),
                FilledButton.tonalIcon(
                  onPressed: () => irAlInicio(context),
                  icon: const Icon(Icons.home),
                  label: const Text('Ir al inicio'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _campoNumero(
    TextEditingController control,
    String etiqueta,
    double minimo,
    double maximo,
    String unidad,
  ) {
    return TextFormField(
      controller: control,
      keyboardType: const TextInputType.numberWithOptions(decimal: true),
      textInputAction: unidad == 'años' ? TextInputAction.done : TextInputAction.next,
      decoration: InputDecoration(labelText: etiqueta, suffixText: unidad),
      validator: (texto) => _validarNumero(texto, minimo, maximo, unidad),
    );
  }

  // Botones para elegir una sola opción.
  Widget _opciones(Map<String, String> opciones, String elegida, void Function(String) alElegir) {
    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: [
        for (final opcion in opciones.entries)
          ChoiceChip(
            label: Text(opcion.value),
            selected: elegida == opcion.key,
            onSelected: (_) => setState(() {
              alElegir(opcion.key);
              _error = null;
            }),
          ),
      ],
    );
  }
}
