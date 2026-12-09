import 'package:flutter/material.dart';

import '../modelos/respuesta_asistente.dart';
import '../servicios/api_uniformes.dart';
import '../widgets/burbujas.dart';
import '../widgets/comunes.dart';
import '../widgets/navegacion.dart';
import '../widgets/tarjetas_chat.dart';
import 'detalle_prenda.dart';
import 'resultado_recomendacion.dart';

// Un mensaje del chat.
class _Mensaje {
  final bool delComprador;
  final String texto;
  final bool esError;
  final RespuestaAsistente? respuesta;

  const _Mensaje({required this.delComprador, required this.texto, this.esError = false, this.respuesta});
}

// La conversación se conserva mientras la app esté abierta.
final List<_Mensaje> _mensajes = [];
Map<String, dynamic> _contexto = {};
Future<void>? _pendiente;

// Texto inicial para que el comprador complete su folio.
const _inicioRastreo = 'consultar mi pedido ';

// (icono, texto del botón, mensaje que se envía)
const _atajos = [
  (Icons.straighten, 'Calcular talla', '¿Qué talla le compro a mi hijo?'),
  (Icons.receipt_long, 'Mi pedido', _inicioRastreo),
  (Icons.swap_horiz, 'Cambios', '¿Puedo cambiar la talla?'),
];

class PantallaChatAsistente extends StatefulWidget {
  const PantallaChatAsistente({super.key});

  @override
  State<PantallaChatAsistente> createState() => _PantallaChatAsistenteState();
}

class _PantallaChatAsistenteState extends State<PantallaChatAsistente> {
  final _control = TextEditingController();
  final _foco = FocusNode();
  final _desplazamiento = ScrollController();

  @override
  void initState() {
    super.initState();
    // Si se salió mientras llegaba una respuesta, se muestra en cuanto llegue.
    _pendiente?.whenComplete(_actualizar);
    _bajarAlFinal();
  }

  @override
  void dispose() {
    _control.dispose();
    _foco.dispose();
    _desplazamiento.dispose();
    super.dispose();
  }

  void _actualizar() {
    if (!mounted) return;
    setState(() {});
    _bajarAlFinal();
  }

  void _bajarAlFinal() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted && _desplazamiento.hasClients) {
        _desplazamiento.animateTo(
          _desplazamiento.position.maxScrollExtent,
          duration: const Duration(milliseconds: 350),
          curve: Curves.easeOut,
        );
      }
    });
  }

  void _usarAtajo(String mensaje) {
    if (mensaje == _inicioRastreo) {
      _control.text = mensaje;
      _foco.requestFocus();
    } else {
      _enviar(mensaje);
    }
  }

  void _enviar(String texto) {
    texto = texto.trim();
    if (texto.isEmpty || _pendiente != null) return;
    _mensajes.add(_Mensaje(delComprador: true, texto: texto));
    _control.clear();
    _pendiente = _preguntar(texto).whenComplete(() => _pendiente = null);
    _pendiente!.whenComplete(_actualizar);
    _foco.requestFocus();
    _actualizar();
  }

  Future<void> _preguntar(String texto) async {
    try {
      final respuesta = await preguntarAsistente(texto, _contexto);
      _contexto = respuesta.contexto ?? _contexto;
      _mensajes.add(_Mensaje(delComprador: false, texto: respuesta.respuesta, respuesta: respuesta));
    } on ErrorApi catch (error) {
      _mensajes.add(_Mensaje(delComprador: false, texto: error.mensaje, esError: true));
    }
  }

  void _borrar() {
    setState(() {
      _mensajes.clear();
      _contexto = {};
    });
  }

  void _abrir(Widget pantalla) {
    Navigator.push(context, MaterialPageRoute(builder: (_) => pantalla));
  }

  @override
  Widget build(BuildContext context) {
    final esperando = _pendiente != null;
    return Scaffold(
      appBar: AppBar(
        titleSpacing: 0,
        title: const Row(
          children: [
            AvatarAsistente(),
            SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Asistente', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
                  Text('Tallas, pedidos y cambios', style: TextStyle(fontSize: 12, color: Colors.white70)),
                ],
              ),
            ),
          ],
        ),
        actions: [
          if (_mensajes.isNotEmpty && !esperando)
            IconButton(
              tooltip: 'Borrar conversación',
              icon: const Icon(Icons.delete_outline),
              onPressed: _borrar,
            ),
          const BotonInicio(),
        ],
      ),
      body: AnchoMaximo(
        child: Column(
          children: [
            Expanded(child: _mensajes.isEmpty ? _bienvenida() : _lista(esperando)),
            if (_mensajes.isNotEmpty) _barraAtajos(esperando),
            _caja(esperando),
          ],
        ),
      ),
    );
  }

  Widget _bienvenida() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Container(
          padding: const EdgeInsets.all(22),
          decoration: degradadoPrincipal,
          child: const Column(
            children: [
              AvatarAsistente(radio: 34),
              SizedBox(height: 12),
              Text(
                '¡Hola! Soy tu asistente de uniformes',
                textAlign: TextAlign.center,
                style: TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.w700),
              ),
              SizedBox(height: 6),
              Text(
                'Escribe tu pregunta o elige por dónde empezar.',
                textAlign: TextAlign.center,
                style: TextStyle(color: Colors.white70),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        _opcion(
          Icons.straighten,
          'Saber qué talla comprar',
          'Te digo qué datos necesito',
          '¿Qué talla le compro a mi hijo?',
        ),
        _opcion(Icons.receipt_long, 'Revisar mi pedido', 'Ten a la mano tu folio', _inicioRastreo),
        _opcion(Icons.swap_horiz, 'Cambiar de talla', 'Plazo y condiciones', '¿Puedo cambiar la talla?'),
      ],
    );
  }

  Widget _opcion(IconData icono, String titulo, String detalle, String mensaje) {
    return Card(
      clipBehavior: Clip.antiAlias,
      child: ListTile(
        leading: CircleAvatar(child: Icon(icono)),
        title: Text(titulo, style: const TextStyle(fontWeight: FontWeight.w600)),
        subtitle: Text(detalle),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => _usarAtajo(mensaje),
      ),
    );
  }

  Widget _lista(bool esperando) {
    return ListView.builder(
      controller: _desplazamiento,
      padding: const EdgeInsets.all(12),
      itemCount: _mensajes.length + (esperando ? 1 : 0),
      itemBuilder: (context, indice) {
        if (indice == _mensajes.length) {
          return const Padding(padding: EdgeInsets.symmetric(vertical: 6), child: Escribiendo());
        }
        final mensaje = _renglon(_mensajes[indice]);
        // Solo el último mensaje entra con animación.
        if (indice != _mensajes.length - 1) return mensaje;
        return TweenAnimationBuilder<double>(
          key: ValueKey(indice),
          tween: Tween(begin: 0, end: 1),
          duration: const Duration(milliseconds: 300),
          builder: (context, avance, hijo) => Opacity(
            opacity: avance,
            child: Transform.translate(offset: Offset(0, 14 * (1 - avance)), child: hijo),
          ),
          child: mensaje,
        );
      },
    );
  }

  Widget _renglon(_Mensaje mensaje) {
    final respuesta = mensaje.respuesta;
    final ficha = respuesta?.ficha;
    final pedido = respuesta?.pedido;
    final productos = respuesta?.productos ?? [];

    final contenido = ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 480),
      child: Column(
        crossAxisAlignment: mensaje.delComprador ? CrossAxisAlignment.end : CrossAxisAlignment.start,
        children: [
          Burbuja(texto: mensaje.texto, delComprador: mensaje.delComprador, esError: mensaje.esError),
          if (ficha != null)
            TarjetaTalla(ficha, alAbrir: () => _abrir(PantallaDetallePrenda(prendaId: ficha.prendaId))),
          if (pedido != null) TarjetaPedido(pedido, alAbrir: () => _abrir(PantallaResultado(resultado: pedido))),
          for (final prenda in productos)
            TarjetaProducto(prenda, alAbrir: () => _abrir(PantallaDetallePrenda(prendaId: prenda.id))),
          if (respuesta?.accion == 'abrir_catalogo' && ficha == null)
            TextButton.icon(
              onPressed: () => irAlInicio(context),
              icon: const Icon(Icons.storefront),
              label: const Text('Abrir el catálogo'),
            ),
        ],
      ),
    );

    if (mensaje.delComprador) {
      return Padding(
        padding: const EdgeInsets.only(left: 48),
        child: Align(alignment: Alignment.centerRight, child: contenido),
      );
    }
    return Padding(
      padding: const EdgeInsets.only(right: 24),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Padding(padding: EdgeInsets.only(top: 4), child: AvatarAsistente()),
          const SizedBox(width: 8),
          Flexible(child: contenido),
        ],
      ),
    );
  }

  Widget _barraAtajos(bool esperando) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
      child: Wrap(
        alignment: WrapAlignment.center,
        spacing: 8,
        runSpacing: 6,
        children: [
          for (final (icono, etiqueta, mensaje) in _atajos)
            ActionChip(
              avatar: Icon(icono, size: 18),
              label: Text(etiqueta),
              onPressed: esperando ? null : () => _usarAtajo(mensaje),
            ),
        ],
      ),
    );
  }

  Widget _caja(bool esperando) {
    const redondeo = OutlineInputBorder(
      borderRadius: BorderRadius.all(Radius.circular(28)),
      borderSide: BorderSide(color: Color(0xFFD5DAE6)),
    );
    return Padding(
      padding: const EdgeInsets.fromLTRB(12, 4, 12, 12),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: _control,
              focusNode: _foco,
              textInputAction: TextInputAction.send,
              onSubmitted: _enviar,
              decoration: const InputDecoration(
                hintText: 'Escribe tu pregunta...',
                contentPadding: EdgeInsets.symmetric(horizontal: 20, vertical: 14),
                border: redondeo,
                enabledBorder: redondeo,
              ),
            ),
          ),
          const SizedBox(width: 8),
          IconButton.filled(
            tooltip: 'Enviar',
            iconSize: 24,
            padding: const EdgeInsets.all(13),
            onPressed: esperando ? null : () => _enviar(_control.text),
            icon: const Icon(Icons.send),
          ),
        ],
      ),
    );
  }
}
