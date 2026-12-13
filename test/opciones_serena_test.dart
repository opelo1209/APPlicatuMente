// Semana 12, segunda parte: botones con respuestas sugeridas de Serena.
import 'package:aptm/pantallas/modulos/opciones_serena.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Widget _envolver(Widget hijo) => MaterialApp(home: Scaffold(body: hijo));

void main() {
  group('leerOpcionesSerena', () {
    test('lee la lista de textos del backend', () {
      expect(leerOpcionesSerena(['Dame un consejo', '¿Qué es la ansiedad?']), [
        'Dame un consejo',
        '¿Qué es la ansiedad?',
      ]);
    });

    test('sin campo o con datos raros no hay botones', () {
      expect(leerOpcionesSerena(null), isEmpty);
      expect(leerOpcionesSerena('Dame un consejo'), isEmpty);
      expect(leerOpcionesSerena([1, '', '  ', null]), isEmpty);
    });
  });

  test('el saludo ofrece las tres cosas que Serena sabe contestar', () {
    expect(opcionesBienvenidaSerena, contains('¿Cómo me ayudas?'));
    expect(opcionesBienvenidaSerena, contains('Dame un consejo'));
    expect(opcionesBienvenidaSerena, contains('Quiero platicarte algo'));
  });

  testWidgets('muestra un botón por opción y manda el texto al tocarlo', (
    tester,
  ) async {
    final elegidas = <String>[];
    await tester.pumpWidget(
      _envolver(
        OpcionesSerena(
          opciones: const ['Dame otro consejo', '¿A dónde puedo pedir ayuda?'],
          color: Colors.green,
          onElegir: elegidas.add,
        ),
      ),
    );

    expect(find.byType(OutlinedButton), findsNWidgets(2));
    await tester.tap(find.text('¿A dónde puedo pedir ayuda?'));
    expect(elegidas, ['¿A dónde puedo pedir ayuda?']);
  });

  testWidgets('sin opciones no dibuja nada', (tester) async {
    await tester.pumpWidget(
      _envolver(
        OpcionesSerena(
          opciones: const [],
          color: Colors.green,
          onElegir: (_) {},
        ),
      ),
    );
    expect(find.byType(OutlinedButton), findsNothing);
  });
}
