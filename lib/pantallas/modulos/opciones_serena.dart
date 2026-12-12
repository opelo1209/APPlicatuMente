import 'package:flutter/material.dart';

// Semana 12, segunda parte (11 dic): «que responda opciones concretas».
// Botones con respuestas sugeridas debajo del último mensaje de Serena. Al
// tocar uno se manda ese texto, como si el estudiante lo hubiera escrito.
// Los manda el backend (campo «opciones» de /chat) en las reglas L6 y L7, y
// la app los pone también en el saludo.

/// Opciones del saludo del chat: las tres cosas que Serena sabe contestar
/// sin que el estudiante tenga que adivinar cómo pedirlas.
const List<String> opcionesBienvenidaSerena = [
  '¿Cómo me ayudas?',
  'Dame un consejo',
  'Quiero platicarte algo',
];

/// Lee el campo «opciones» de la respuesta del backend; ignora lo que no
/// sea texto y los textos vacíos (versiones anteriores no lo mandan).
List<String> leerOpcionesSerena(Object? crudo) {
  if (crudo is! List) return const [];
  return [
    for (final item in crudo)
      if (item is String && item.trim().isNotEmpty) item.trim(),
  ];
}

class OpcionesSerena extends StatelessWidget {
  const OpcionesSerena({
    super.key,
    required this.opciones,
    required this.color,
    required this.onElegir,
  });

  final List<String> opciones;
  final Color color;
  final ValueChanged<String> onElegir;

  IconData _icono(String opcion) {
    final t = opcion.toLowerCase();
    if (t.contains('consejo') || t.contains('idea')) {
      return Icons.lightbulb_outline_rounded;
    }
    if (t.contains('ayuda')) return Icons.support_agent_rounded;
    if (t.contains('platicar')) return Icons.chat_bubble_outline_rounded;
    if (t.startsWith('¿qué es')) return Icons.menu_book_rounded;
    return Icons.touch_app_outlined;
  }

  @override
  Widget build(BuildContext context) {
    if (opciones.isEmpty) return const SizedBox.shrink();
    final isDark = Theme.of(context).brightness == Brightness.dark;
    return Padding(
      // Alineado con el texto de la burbuja (avatar de 32 + 8 de espacio).
      padding: const EdgeInsets.only(left: 40, right: 16, bottom: 14),
      child: Semantics(
        container: true,
        label: 'Opciones sugeridas por Serena',
        child: Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final opcion in opciones)
              OutlinedButton.icon(
                onPressed: () => onElegir(opcion),
                icon: Icon(_icono(opcion), size: 16),
                label: Text(opcion),
                style: OutlinedButton.styleFrom(
                  foregroundColor: color,
                  backgroundColor: isDark
                      ? color.withValues(alpha: 0.12)
                      : color.withValues(alpha: 0.06),
                  side: BorderSide(color: color.withValues(alpha: 0.55)),
                  shape: const StadiumBorder(),
                  padding: const EdgeInsets.symmetric(
                    horizontal: 14,
                    vertical: 10,
                  ),
                  textStyle: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                  ),
                  minimumSize: const Size(48, 40),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
