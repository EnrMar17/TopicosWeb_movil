// Los datos que el formulario manda al servidor. El nivel no va: lo toma el servidor de la prenda.
class Alumno {
  final int prendaId;
  final String nombreAlumno;
  final double estaturaCm;
  final double pesoKg;
  final double edadAnios;
  final String genero;
  final String ajuste;
  final bool crecimiento;

  const Alumno({
    required this.prendaId,
    required this.nombreAlumno,
    required this.estaturaCm,
    required this.pesoKg,
    required this.edadAnios,
    required this.genero,
    required this.ajuste,
    required this.crecimiento,
  });

  Map<String, dynamic> toJson() => {
    'prenda_id': prendaId,
    'nombre_alumno': nombreAlumno,
    'estatura_cm': estaturaCm,
    'peso_kg': pesoKg,
    'edad_anios': edadAnios,
    'genero': genero,
    'ajuste': ajuste,
    'crecimiento': crecimiento ? 1 : 0,
  };
}
