import 'package:flutter/material.dart';

import 'widgets/comunes.dart';

// Azul marino de uniforme con un acento ámbar. Un solo lugar para el estilo de toda la app.
ThemeData temaUniformes() {
  const azul = azulUniforme;
  final colores = ColorScheme.fromSeed(seedColor: azul).copyWith(
    primary: azul,
    onPrimary: Colors.white,
    tertiaryContainer: const Color(0xFFFFE6B0),
    onTertiaryContainer: const Color(0xFF3D2E00),
  );
  final redondeo = BorderRadius.circular(12);

  return ThemeData(
    useMaterial3: true,
    // Las pantallas entran deslizándose y desvaneciéndose, igual en todas las plataformas.
    pageTransitionsTheme: PageTransitionsTheme(
      builders: {
        for (final plataforma in TargetPlatform.values)
          plataforma: const FadeForwardsPageTransitionsBuilder(),
      },
    ),
    snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating),
    colorScheme: colores,
    scaffoldBackgroundColor: const Color(0xFFF3F5FA),
    appBarTheme: const AppBarTheme(backgroundColor: azul, foregroundColor: Colors.white),
    cardTheme: CardThemeData(
      color: Colors.white,
      elevation: 1,
      margin: const EdgeInsets.symmetric(vertical: 5),
      shape: RoundedRectangleBorder(borderRadius: redondeo),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(borderRadius: redondeo),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(64, 48),
        shape: RoundedRectangleBorder(borderRadius: redondeo),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(64, 48),
        shape: RoundedRectangleBorder(borderRadius: redondeo),
      ),
    ),
  );
}
