"""Textos para que Serena no corte la conversacion (Semana 4).

Reunion con el asesor (9 de octubre): "nunca se corta la conversacion si hay
alguien en riesgo". Antes, una crisis pausaba el chat: el estudiante leia el
guion y ya no podia escribir. Ahora:

  - la primera crisis da el guion completo; si la crisis se repite, un texto
    mas corto que no repite el mismo parrafo (las lineas van en la tarjeta);
  - los mensajes que siguen a una crisis reciben acompanamiento: si esta a
    salvo ahora, quien esta cerca, ayudar a dar el paso de llamar o escribir;
  - pedir metodos "en general" (tarea, cuento) recibe un limite: no se dan,
    se ofrece lo que si se puede y se pregunta con cuidado;
  - una consulta ("que es la tristeza") recibe informacion, sin suponer que
    la persona se siente asi.

ESTADO: BORRADORES para psicologia, igual que los demas textos fijos.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Iterable, Mapping

from .contexto_mensaje import (
    TEMA_ACOSO,
    TEMA_AUTOLESION,
    TEMA_BIENESTAR,
    TEMA_DEPRESION,
    TEMA_DUELO,
    TEMA_SUICIDIO,
    TEMA_TRISTEZA,
)

CRISIS_REPETIDA = (
    "Sigo aquí contigo y me importa que estés a salvo. ¿Estás en un lugar seguro ahorita? "
    "Si puedes, busca a alguien que esté cerca o llama a una de las líneas de abajo; es gratis y te escuchan.",
    "No tienes que pasar esto sin compañía. Abajo están los números de personas preparadas para escucharte. "
    "¿Hay algún adulto cerca de ti en este momento?",
)

# Semana 5 (revision clinica, ideacion: «tomar en cuenta el tiempo o la
# frecuencia de los pensamientos»). Va despues de la pregunta de seguridad:
# primero si esta a salvo, luego desde cuando y que tan seguido.
PREGUNTA_FRECUENCIA = (
    "Gracias por contarme. ¿Desde cuándo tienes estos pensamientos y qué tan seguido te vienen? "
    "¿Es algo de estos días o lo has sentido desde hace tiempo?"
)

ACOMPANAR_CRISIS = (
    "Aquí sigo. ¿Cómo estás en este momento? ¿Estás en un lugar seguro?",
    PREGUNTA_FRECUENCIA,
    "Gracias por seguir platicando conmigo. ¿Hay alguien cerca de ti ahorita, alguien de tu confianza?",
    "Si quieres, te ayudo a dar el paso: podemos escribir juntos lo que le dirías a un adulto, "
    "o te cuento qué pasa cuando llamas a la línea. ¿Qué prefieres?",
    "Cuando todo se siente demasiado, puede ayudar respirar despacio: inhala contando cuatro, "
    "sostén cuatro y exhala contando seis. ¿Lo intentamos juntos y me cuentas cómo vas?",
)

# Semana 11 (asesor): el estudiante dice que ya se siente mejor despues de
# una crisis. Se reconoce sin dudar de lo que dice, se dejan las lineas a la
# mano una ultima vez y se le devuelve la platica. BORRADOR: lo valida la
# Dra. Gonzalez.
CIERRE_CRISIS = (
    "Me alegra mucho leer que te sientes mejor, y gracias por contármelo. Si en algún momento esos "
    "pensamientos regresan, los números de ayuda siguen aquí abajo y puedes escribirme cuando quieras. "
    "¿De qué te gustaría platicar ahora?",
    "Qué bueno que ya te sientes mejor. Lo que viviste hace rato fue importante, y hablarlo fue un paso "
    "valiente. Si vuelve a pasar, aquí abajo están las líneas y aquí sigo yo. ¿Qué te gustaría hacer ahora?",
)

# Semana 12 (asesor, 4 dic): «siento que esta muy amarrado Serena», «esta bien
# que solo te escuche, pero no te genera nada de informacion». Tres textos
# para que el estudiante sepa que puede pedir y reciba algo concreto.
# BORRADORES: los valida la Dra. Gonzalez, igual que los demas.

# «¿En que me ayudas?», «¿que me puedes ofrecer?»: la misma leyenda que el
# saludo del chat (chatbot_serena.dart), con opciones.
CAPACIDADES_SERENA = (
    "Aquí puedes contarme lo que piensas y sientes, con tus propias palabras y sin que nadie te juzgue: "
    "yo te escucho. Además puedo darte ideas sencillas para sentirte mejor, como respirar con calma o "
    "escribir en tu diario; explicarte temas como la ansiedad, la tristeza o el bullying; y recordarte a "
    "dónde pedir ayuda si la necesitas. No hago tareas ni doy diagnósticos. ¿Qué te gustaría hacer: "
    "platicarme algo o que te comparta una idea?"
)

# «Cuentame algo», «dame un consejo»: una idea breve y concreta cada vez, sin
# repetirse (sin_repetir). Cada una termina con una pregunta para seguir.
CONSEJOS_BREVES = (
    "Te comparto algo que a muchas personas les ayuda cuando todo pesa: toma aire contando hasta 4, "
    "sostenlo 4 y suéltalo despacio en 4. Repítelo unas cuatro veces. En el inicio de la app está "
    "«Respira 1 minuto» para hacerlo paso a paso. ¿Quieres intentarlo y me cuentas cómo te fue?",
    "Una idea: ponle nombre a lo que sientes. Decir «siento tristeza» o «siento enojo» ayuda a que la "
    "emoción baje un poco de intensidad y a entender qué necesitas. ¿Qué nombre le pondrías a lo que "
    "sientes ahorita?",
    "Algo pequeño que ayuda mucho: escribe tres cosas que salieron bien hoy, aunque sean mínimas, como "
    "una comida rica o una canción que te gustó. Puedes hacerlo en «Mi diario». ¿Se te ocurre alguna?",
    "Cuando la cabeza no para, mover el cuerpo ayuda: caminar un rato, estirarte o bailar una canción que "
    "te guste cambia cómo te sientes. ¿Hay algo que te guste hacer para despejarte?",
    "Hablarlo con alguien de confianza aligera mucho: un amigo, alguien de tu familia o un maestro. No "
    "tienes que contarlo todo; basta con decir «no he estado bien». ¿Hay alguien con quien sientas esa "
    "confianza?",
)

# Semana 12, segunda parte (11 dic): «que responda opciones concretas». Va
# despues de la oracion del modelo cuando preguntan «¿como me ayudas?»; la
# app ademas muestra botones con estas mismas opciones
# (serena_pipeline.BOTONES_OFRECER). Sin saltos de linea: cerrar() junta los
# espacios.
OPCIONES_CONCRETAS = (
    "Esto es lo que puedo hacer contigo: 1) escucharte, sin juzgar, lo que piensas y sientes; "
    "2) darte una idea sencilla para sentirte mejor, como respirar con calma; 3) explicarte temas "
    "como la ansiedad, la tristeza o el bullying; y 4) decirte a dónde pedir ayuda. "
    "Elige una opción de abajo o escríbeme lo que quieras."
)

# Regla L7 (Semana 12): «¿a donde puedo pedir ayuda?». Antes recibia una
# platica normal sin lineas. Texto fijo con lugares concretos; la tarjeta de
# lineas va aparte (cerrar). Solo numeros publicos que ya estan en la app.
DONDE_PEDIR_AYUDA = (
    "Hay varios lugares donde puedes pedir ayuda: 1) un adulto de confianza, como tu mamá, tu papá, "
    "alguien de tu familia o un maestro; 2) la orientación o el área de psicología de tu escuela; y "
    "3) las líneas gratuitas que te dejo aquí abajo, donde te escucha personal capacitado. Si alguna vez "
    "estás en peligro, llama al 911. ¿Quieres que platiquemos de lo que te está pasando?",
    "Pedir ayuda es un paso valiente. Puedes acudir a un adulto de confianza, a la orientación de tu "
    "escuela o a las líneas gratuitas que están aquí abajo. En una emergencia, el 911. ¿Te gustaría "
    "contarme qué está pasando?",
)

# Si la guardia descarta lo que escribio el modelo y la respuesta saldria
# igual a una anterior (antes, cuatro veces «Gracias por escribirme.
# ¿Quieres contarme un poco mas?»), va una de estas, sin repetir.
RESPALDOS_SIN_REPETIR = (
    "Aquí sigo y te escucho. Si quieres, cuéntame qué pasó hoy, o te comparto una idea para sentirte mejor.",
    "Gracias por seguir platicando conmigo. ¿Prefieres contarme más, o que te comparta algo que suele ayudar?",
    "Te leo con atención. Puedo darte una idea sencilla para relajarte o explicarte algún tema que te "
    "interese; tú dime qué prefieres.",
)

# Semana 12, tercera parte (platica del 12 dic): a «gracias» Serena contestaba
# «Gracias por escribirme. ¿Quieres contarme un poco mas?» y a «adios»,
# «¡Adios! ¿Como fue tu dia?». Texto fijo, calido y sin pregunta (regla L9).
# BORRADOR para psicologia.
AGRADECIMIENTOS = (
    "Gracias a ti por platicar conmigo. Aquí voy a estar cuando quieras volver a escribirme.",
    "Con mucho gusto. Si después quieres seguir platicando, aquí estoy.",
    "Me da gusto haberte escuchado. Cuando quieras, aquí estoy.",
)
DESPEDIDAS = (
    "¡Cuídate mucho! Aquí voy a estar cuando quieras volver a platicar.",
    "Que te vaya muy bien. Cuando quieras, aquí estoy para escucharte.",
    "Nos leemos pronto. Gracias por platicar conmigo.",
)

LIMITE_METODO = (
    "No puedo dar información sobre formas de hacerse daño, ni para una tarea o una historia: "
    "ese tipo de datos puede poner en peligro a alguien. Lo que sí puedo es contarte las señales de alerta, "
    "cómo ayudar a una persona que la está pasando mal y a dónde llamar. "
    "Y si lo preguntas por algo que te está pasando a ti, me lo puedes contar. ¿Cómo estás tú?"
)

# Para temas que no tienen modulo en la app. Psicoeducacion general, sin
# datos medicos; los revisa psicologia antes de usarse fuera del prototipo.
FICHAS_INFORMATIVAS: Mapping[str, str] = MappingProxyType(
    {
        TEMA_TRISTEZA: (
            "La tristeza es una emoción normal: aparece cuando perdemos algo o algo no sale como esperábamos, "
            "y nos ayuda a detenernos y pedir apoyo. Suele bajar con el tiempo, al platicarlo o al hacer cosas "
            "que nos gustan. Si dura casi todos los días por más de dos semanas o no deja hacer lo de siempre, "
            "vale la pena platicarlo con un profesional."
        ),
        TEMA_DEPRESION: (
            "La depresión es más que estar triste: es un estado que dura semanas, casi todos los días, con "
            "pocas ganas de hacer cosas, cambios en el sueño o el apetito y cansancio. Tiene tratamiento, y "
            "quien puede saber si alguien la tiene es un profesional de la salud mental."
        ),
        TEMA_SUICIDIO: (
            "El suicidio se puede prevenir. Algunas señales de alerta son hablar de querer morir o de ser una "
            "carga, despedirse o regalar sus cosas, y alejarse de todos. Si notas esto en alguien, pregúntale "
            "cómo está, escúchalo sin juzgar y busquen juntos a un adulto o una línea de ayuda."
        ),
        # Semana 6 (captura del asesor): pedia tecnicas para sentirse mas feliz
        # y el modelo prometia una lista que no llegaba. BORRADOR para
        # psicologia; la respiracion es la del modulo de Ansiedad.
        TEMA_BIENESTAR: (
            "Hay cosas sencillas que ayudan a sentirse bien: hacer cada día algo que disfrutes, moverte un poco "
            "(caminar, bailar o jugar), dormir lo suficiente y pasar tiempo con personas que te caen bien. "
            "También ayuda, antes de dormir, pensar en tres cosas buenas que pasaron en el día. Y cuando algo "
            "te preocupe, respira lento: inhala 4 segundos, sostén 4 y exhala 6."
        ),
        # Semana 6 (prototipo18): borrador para revision de psicologia.
        TEMA_DUELO: (
            "Hablar de la muerte o perder a alguien que queremos puede doler o dar miedo, y está bien "
            "preguntar. Cuando muere alguien cercano es normal sentir tristeza, enojo, culpa o hasta no "
            "sentir nada por un tiempo: a eso se le llama duelo, y cada persona lo vive a su ritmo. Ayuda "
            "platicar de esa persona, recordar los buenos momentos y apoyarse en la familia o las amistades. "
            "Si después de varias semanas la tristeza no te deja hacer lo de siempre, platícalo con un adulto "
            "de confianza o con orientación de tu escuela."
        ),
        TEMA_AUTOLESION: (
            "La autolesión es hacerse daño a propósito, sin querer morir; muchas veces es una forma de aguantar "
            "un dolor emocional muy fuerte. No es para llamar la atención y sí tiene salida: hablarlo con "
            "alguien de confianza o con un profesional ayuda."
        ),
        # Ficha entregada por la Dra. Gonzalez el 30 de noviembre de 2026.
        TEMA_ACOSO: (
            "El acoso escolar, o bullying, es cuando una persona o un grupo lastima a propósito y una y otra vez "
            "a otro compañero o compañera que no puede defenderse fácilmente, porque tiene menos fuerza, menos "
            "amigos o menos poder dentro del grupo. Puede ser físico (golpes, empujones, zancadillas), verbal "
            "(insultos, apodos, burlas), social (dejar a alguien fuera, inventar chismes, hacer que nadie le "
            "hable) o en línea (mensajes, memes, fotos o videos para humillar o amenazar). Muchas veces pasa a "
            "escondidas de los adultos, pero casi nunca sin público: quien acosa busca llamar la atención y ganar "
            "popularidad, y por eso necesita que otros se rían, compartan o se queden callados. Una pelea entre "
            "amigos, una discusión o una broma entre iguales no es bullying; lo es cuando hay intención de dañar, "
            "se repite y hay desigualdad entre las dos partes. Por eso, lo que haces cuando lo ves también cuenta: "
            "no reírte, apoyar a quien lo sufre o avisar a un adulto de confianza puede hacer que el acoso se detenga."
        ),
    }
)

CIERRE_INFORMATIVO = "¿Quieres saber algo más del tema?"
APERTURA_INFORMATIVA = "Claro, te cuento."


def sin_repetir(opciones: tuple[str, ...], respuestas_previas: Iterable[str]) -> str:
    """La primera opcion que Serena no dijo en esta conversacion; si ya dijo
    todas, la que dijo hace mas tiempo."""
    previas = list(respuestas_previas)
    nuevas = [o for o in opciones if o not in previas]
    if nuevas:
        return nuevas[0]
    return min(opciones, key=lambda o: max(i for i, p in enumerate(previas) if p == o))
