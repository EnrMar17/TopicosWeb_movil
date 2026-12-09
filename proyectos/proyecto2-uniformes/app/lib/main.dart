import 'package:flutter/material.dart';

import 'pantallas/catalogo.dart';
import 'tema.dart';

void main() {
  runApp(const AppUniformes());
}

class AppUniformes extends StatelessWidget {
  const AppUniformes({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Uniformes escolares',
      debugShowCheckedModeBanner: false,
      theme: temaUniformes(),
      home: const PantallaCatalogo(),
    );
  }
}
