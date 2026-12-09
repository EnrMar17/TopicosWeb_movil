// Modelos que acepta el servidor (clave -> nombre).
const modelosIA = {'arbol': 'Árbol de decisión', 'bosque': 'Random Forest', 'red': 'Red neuronal'};

String nombreModelo(String clave) => modelosIA[clave] ?? clave;

// Datos que el formulario manda al servidor (el nivel lo toma de la prenda).
class Alumno {
  final int prendaId;
  final String nombreAlumno;
  final double estaturaCm;
  final double pesoKg;
  final double edadAnios;
  final String genero;
  final String ajuste;
  final bool crecimiento;
  final String modelo;

  const Alumno({
    required this.prendaId,
    required this.nombreAlumno,
    required this.estaturaCm,
    required this.pesoKg,
    required this.edadAnios,
    required this.genero,
    required this.ajuste,
    required this.crecimiento,
    this.modelo = 'arbol',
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
    'modelo': modelo,
  };
}
