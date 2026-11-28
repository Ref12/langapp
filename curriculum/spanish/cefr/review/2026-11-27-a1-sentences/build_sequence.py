"""Rebuild teaching/a1/sequence.yaml (course order) and add the fixed-expression records.

Run from the repo root:  python curriculum/spanish/cefr/review/2026-11-27-a1-sentences/build_sequence.py
It reads the sequence as of the 2026-11-18 inventory (git show of the first commit of this work, kept
in sequence-before.yaml next to this script), places hand-picked head units per module, and
chunks the remaining words of each module in their old order.
"""
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PHRASES = {
    "buenos-dias": ("buenos días", "good morning"),
    "buenas-tardes": ("buenas tardes", "good afternoon"),
    "buenas-noches": ("buenas noches", "good evening; good night"),
    "hasta-luego": ("hasta luego", "see you later"),
    "hasta-manana": ("hasta mañana", "see you tomorrow"),
    "nos-vemos": ("nos vemos", "see you"),
    "como-estas": ("¿cómo estás?", "how are you? (informal)"),
    "que-tal": ("¿qué tal?", "how's it going?"),
    "muy-bien": ("muy bien", "very well, fine"),
    "mas-o-menos": ("más o menos", "so-so; more or less"),
    "por-favor": ("por favor", "please"),
    "de-nada": ("de nada", "you're welcome"),
    "con-permiso": ("con permiso", "excuse me (passing by)"),
    "lo-siento": ("lo siento", "I'm sorry"),
    "y-tu": ("¿y tú?", "and you? (informal)"),
    "y-usted": ("¿y usted?", "and you? (formal)"),
    "como-esta-usted": ("¿cómo está usted?", "how are you? (formal)"),
    "igualmente": ("igualmente", "likewise"),
    "me-llamo": ("me llamo", "my name is"),
    "como-te-llamas": ("¿cómo te llamas?", "what's your name? (informal)"),
    "como-se-llama": ("¿cómo se llama?", "what is your name? (formal)"),
    "mucho-gusto": ("mucho gusto", "nice to meet you"),
    "de-donde-eres": ("¿de dónde eres?", "where are you from? (informal)"),
    "de-donde-es-usted": ("¿de dónde es usted?", "where are you from? (formal)"),
    "cuantos-anhos-tienes": ("¿cuántos años tienes?", "how old are you?"),
    "como-se-escribe": ("¿cómo se escribe?", "how do you spell it?"),
    "donde-esta": ("¿dónde está?", "where is it?"),
    "hay": ("hay", "there is; there are"),
    "no-hay": ("no hay", "there is no; there are no"),
    "esta-cerca": ("está cerca", "it is near"),
    "que-dia-es": ("¿qué día es hoy?", "what day is it today?"),
    "que-hora-es": ("¿qué hora es?", "what time is it?"),
    "a-que-hora": ("¿a qué hora?", "at what time?"),
    "que-tiempo-hace": ("¿qué tiempo hace?", "what's the weather like?"),
    "hace-calor": ("hace calor", "it is hot (weather)"),
    "hace-frio": ("hace frío", "it is cold (weather)"),
    "feliz-cumpleanhos": ("feliz cumpleaños", "happy birthday"),
    "salud": ("¡salud!", "cheers; bless you"),
    "buen-provecho": ("buen provecho", "enjoy your meal"),
    "la-cuenta-por-favor": ("la cuenta, por favor", "the check, please"),
    "que-desea": ("¿qué desea?", "what would you like? (formal)"),
    "para-mi": ("para mí", "for me"),
    "me-gusta": ("me gusta", "I like it"),
    "no-me-gusta": ("no me gusta", "I don't like it"),
    "me-encanta": ("me encanta", "I love it"),
    "a-la-derecha": ("a la derecha", "to the right"),
    "a-la-izquierda": ("a la izquierda", "to the left"),
    "todo-recto": ("todo recto", "straight ahead"),
    "cuanto-cuesta": ("¿cuánto cuesta?", "how much does it cost?"),
    "cuanto-es": ("¿cuánto es?", "how much is it?"),
    "a-que-te-dedicas": ("¿a qué te dedicas?", "what do you do for work?"),
    "no-entiendo": ("no entiendo", "I don't understand"),
    "como-se-dice": ("¿cómo se dice...?", "how do you say...?"),
    "que-significa": ("¿qué significa...?", "what does ... mean?"),
    "mas-despacio": ("más despacio, por favor", "more slowly, please"),
    "tengo-hambre": ("tengo hambre", "I'm hungry"),
    "tengo-sed": ("tengo sed", "I'm thirsty"),
    "tengo-frio": ("tengo frío", "I'm cold"),
    "tengo-calor": ("tengo calor", "I'm hot"),
    "me-duele": ("me duele", "it hurts (me)"),
    "de-acuerdo": ("de acuerdo", "okay; agreed"),
    "claro-que-si": ("claro que sí", "of course"),
    "por-supuesto": ("por supuesto", "of course"),
    "buena-suerte": ("buena suerte", "good luck"),
    "buen-viaje": ("buen viaje", "have a good trip"),
    "que-pasa": ("¿qué pasa?", "what's happening?"),
    "un-momento": ("un momento", "just a moment"),
}
MOVE_TO_A2 = ["sexto.adj", "septimo.adj", "octavo.adj", "noveno.adj", "decimo.adj", "quinto.adj"]
# module id -> (title, head units, extra items placed in the pool, moved-in items)
P = lambda *s: ["phrase." + x for x in s]
HEADS = {
 1: ["hola.intj phrase.buenos-dias phrase.buenas-tardes phrase.buenas-noches a1.punctuation",
     "adios.intj phrase.hasta-luego phrase.hasta-manana phrase.nos-vemos a1.greetings-farewells",
     "phrase.como-estas phrase.que-tal bien.adv phrase.muy-bien y.conj",
     "mal.adv regular.adj muy.adv phrase.mas-o-menos gracias.intj",
     "phrase.por-favor favor.noun phrase.de-nada perdon.intj phrase.con-permiso permiso.noun",
     "phrase.lo-siento si.adv no.adv tambien.adv a1.alphabet-sounds a1.stress-accents",
     "a1.ser-present ser.verb yo.pron tu.pron usted.pron",
     "a1.subject-pronouns a1.tu-usted el.pron ella.pron nosotros.pron",
     "ustedes.pron a1.ustedes phrase.y-tu phrase.y-usted phrase.como-esta-usted",
     "bienvenido.adj encantado.adj phrase.igualmente senhor.noun senhora.noun",
     "phrase.me-llamo phrase.como-te-llamas phrase.como-se-llama me.pron te.pron",
     "phrase.mucho-gusto gusto.noun placer.noun mucho.det senhorita.noun saludo.noun despedida.noun"],
 2: ["a1.question-words donde.adv de.prep phrase.de-donde-eres phrase.de-donde-es-usted",
     "a1.noun-gender a1.definite-articles el.det la.det nombre.noun",
     "a1.indefinite-articles un.det una.det pais.noun ciudad.noun",
     "a1.noun-plural amigo.noun companhero.noun profesor.noun estudiante.noun",
     "a1.negation a1.yes-no-questions como.adv quien.pron que.pron",
     "a1.adj-agreement mexicano.adj americano.adj estadounidense.adj canadiense.adj",
     "a1.present-ar hablar.verb ingles.adj espanhol.adj idioma.noun",
     "a1.present-er-ir vivir.verb en.prep frances.adj portugues.adj"],
 3: ["a1.cardinal-0-100 numero.noun uno.num dos.num tres.num",
     "cuatro.num cinco.num seis.num siete.num ocho.num",
     "nueve.num diez.num cero.num once.num doce.num",
     "a1.tener-present tener.verb edad.noun anho.noun phrase.cuantos-anhos-tienes",
     "trece.num catorce.num quince.num dieciseis.num diecisiete.num",
     "dieciocho.num diecinueve.num veinte.num veintiuno.num treinta.num",
     "cuarenta.num cincuenta.num sesenta.num setenta.num ochenta.num",
     "noventa.num cien.num ciento.num mil.num millon.noun",
     "mas.adv menos.adv sumar.verb restar.verb phrase.como-se-escribe"],
 4: ["a1.possessives mi.det tu.det su.det nuestro.det",
     "familia.noun padre.noun madre.noun mama.noun papa.noun",
     "hermano.noun hermana.noun hijo.noun hija.noun abuelo.noun"],
 5: ["a1.adj-position casa.noun grande.adj pequenho.adj nuevo.adj",
     "bueno.adj malo.adj bonito.adj feo.adj puerta.noun",
     "a1.connectors pero.conj o.conj porque.conj que.conj",
     "a1.quantifiers feliz.adj triste.adj contento.adj enojado.adj"],
 6: ["a1.estar-present estar.verb aqui.adv alli.adv phrase.donde-esta",
     "phrase.esta-cerca cerca.adv lejos.adv delante.adv detras.adv",
     "a1.hay phrase.hay phrase.no-hay habitacion.noun cuarto.noun",
     "a1.demonstratives este.det ese.det aquel.det cocina.noun sala.noun",
     "a1.basic-prepositions por.prep sobre.prep entre.prep junto.adj lado.noun"],
 7: ["a1.dates-days phrase.que-dia-es hoy.adv lunes.noun martes.noun",
     "miercoles.noun jueves.noun viernes.noun sabado.noun domingo.noun",
     "manhana.adv ayer.adv semana.noun mes.noun dia.noun",
     "a1.time-telling phrase.que-hora-es phrase.a-que-hora hora.noun minuto.noun",
     "mediodia.noun medianoche.noun tarde.adv noche.noun",
     "a1.weather-hacer phrase.que-tiempo-hace phrase.hace-calor phrase.hace-frio tiempo.noun",
     "a1.time-adverbs hasta.prep luego.adv pronto.adv phrase.feliz-cumpleanhos"],
 8: ["a1.reflexive-present se.pron levantarse.verb ducharse.verb banharse.verb",
     "desayunar.verb trabajar.verb estudiar.verb cenar.verb descansar.verb",
     "temprano.adv siempre.adv nunca.adv todavia.adv ya.adv",
     "a1.irregular-yo salir.verb conocer.verb llegar.verb terminar.verb"],
 9: ["agua.noun cafe.noun leche.noun phrase.salud phrase.buen-provecho",
     "comer.verb beber.verb tomar.verb pan.noun jugo.noun"],
 10: ["a1.polite-requests phrase.la-cuenta-por-favor phrase.que-desea phrase.para-mi cuenta.noun",
      "restaurante.noun menu.noun mesero.noun mesa.noun comida.noun",
      "a1.stem-e-ie a1.stem-o-ue a1.stem-e-i a1.querer-poder-inf querer.verb poder.verb"],
 11: ["a1.gustar gustar.verb phrase.me-gusta phrase.no-me-gusta phrase.me-encanta",
      "a1.also-neither deporte.noun futbol.noun musica.noun pelicula.noun"],
 12: ["a1.ir-present ir.verb a1.contractions a.prep centro.noun",
      "calle.noun parque.noun banco.noun supermercado.noun cine.noun"],
 13: ["derecha.noun izquierda.noun phrase.a-la-derecha phrase.a-la-izquierda mapa.noun",
      "recto.adj phrase.todo-recto norte.noun sur.noun oeste.noun"],
 14: ["phrase.cuanto-cuesta phrase.cuanto-es dinero.noun precio.noun peso.noun"],
 15: ["phrase.no-entiendo phrase.como-se-dice phrase.que-significa phrase.mas-despacio phrase.a-que-te-dedicas"],
 16: ["phrase.tengo-hambre phrase.tengo-sed phrase.tengo-frio phrase.tengo-calor hambre.noun"],
 17: ["a1.ir-a-infinitive phrase.de-acuerdo phrase.claro-que-si phrase.por-supuesto phrase.buena-suerte",
      "phrase.buen-viaje phrase.que-pasa phrase.un-momento a1.tener-que a1.estar-gerund"],
}
MOVE = {  # item -> module it is taught in (appended to that module's pool)
 "lo.pron": 17, "asi.adv": 17, "este.det": 6, "mi.det": 4, "tu.det": 4,
 "la.det": 2, "el.det": 2, "un.det": 2, "una.det": 2, "que.pron": 2, "como.adv": 2, "quien.pron": 2, "donde.adv": 2,
 "bueno.adj": 5, "su.det": 4, "senhor.noun": 1, "senhora.noun": 1, "senhorita.noun": 1,
 "don.noun": 2, "donha.noun": 2, "todo.det": 3,
 "llamar.verb": 2, "presentar.verb": 2, "disculpar.verb": 2,
 "anho.noun": 3, "tener.verb": 3, "sumar.verb": 3, "restar.verb": 3, "cuanto.adv": 3,
 "querer.verb": 10, "poder.verb": 10, "hacer.verb": 8, "ir.verb": 12, "estar.verb": 6,
 "ser.verb": 1, "pero.conj": 5, "o.conj": 5, "porque.conj": 5,
 "adios.intj": 1, "hola.intj": 1,
 "adj-agreement": 2,
}
AFTER = {16: [("dolerV", "phrase.me-duele")]}
OLD = HERE / "sequence-before.yaml"
TITLES = {1: "Greet and introduce yourself", 2: "Say your name and origin", 3: "Count and say your age",
          4: "Talk about your family", 5: "Describe people and things", 6: "Say where things are",
          7: "Talk about days and weather", 8: "Describe your daily routine", 9: "Name foods and drinks",
          10: "Order at a restaurant", 11: "Talk about likes and hobbies", 12: "Name places in town",
          13: "Ask for directions", 14: "Shop for clothes", 15: "Talk about work and school",
          16: "Describe your body and health", 17: "Make plans and chat"}


BAD = []


def main():
    old = yaml.safe_load(OLD.read_text(encoding="utf8"))
    vocab_path = ROOT / "levels/a1/vocabulary.yaml"
    ids = [r["id"] for r in yaml.safe_load(vocab_path.read_text(encoding="utf8"))]
    gids = [r["id"] for r in yaml.safe_load((ROOT / "levels/a1/grammar.yaml").read_text(encoding="utf8"))]
    known = set(ids) | set(gids) | {"es.phrase." + k for k in PHRASES}
    for m in MOVE_TO_A2:
        known.discard("es." + m)

    def res(name):
        full = "es." + name
        if full in known:
            return full
        cand = [k for k in known if k.startswith(full + ".")]
        if len(cand) == 1:
            return cand[0]
        BAD.append(name)
        return full

    pools = {}
    order = {}
    for mi, mod in enumerate(old["modules"], 1):
        pools[mi] = [i for u in mod["units"] for i in u["items"]]
    for mi, items in pools.items():
        for i in items:
            order[i] = (mi, len(order))
    placed = {}
    heads = {}
    for mi, units in HEADS.items():
        heads[mi] = []
        for u in units:
            row = [res(x) for x in u.split()]
            for i in row:
                if i in placed:
                    raise SystemExit(f"{i} placed twice: {placed[i]} and head of {mi}")
                placed[i] = mi
            heads[mi].append(row)
    dest = {}
    for name, mi in MOVE.items():
        if name == "adj-agreement":
            continue
        dest[res(name)] = mi
    if BAD:
        raise SystemExit("unresolved: " + " ".join(sorted(set(BAD))))
    mods = []
    for mi in range(1, 18):
        pool = [i for i in pools[mi] if i not in placed and i not in dest and ("es." + i[3:] ) and i in known]
        pool += [i for i, d in dest.items() if d == mi and i not in placed and i in known]
        for anchor, extra in AFTER.get(mi, []):
            pool.insert(pool.index(res(anchor.replace("V", ".verb"))) + 1, res(extra))
        # phrases listed nowhere else are not expected
        hu = heads[mi]
        low, high = 8, 12
        n_rest = max(0, round(len(pool) / 5.3))
        n_rest = min(n_rest, high - len(hu))
        if len(hu) + n_rest < low:
            n_rest = low - len(hu)
        units = list(hu)
        if pool:
            n_rest = max(1, n_rest)
            base, extra = divmod(len(pool), n_rest)
            pos = 0
            for k in range(n_rest):
                size = base + (1 if k < extra else 0)
                units.append(pool[pos:pos + size])
                pos += size
        mods.append({"id": f"es.a1.m{mi:02d}", "title": TITLES[mi],
                     "units": [{"id": f"es.a1.m{mi:02d}.u{k + 1:02d}", "items": u} for k, u in enumerate(units)]})
    out = ["# A1 teaching sequence: a standard beginner course order. Units of about 5 items (words, fixed phrases and grammar together),",
           "# modules of 8-12 units. Items are ids from levels/a1/vocabulary.yaml and levels/a1/grammar.yaml; grammar comes before the words that need it.",
           "# Built by review/2026-11-27-a1-sentences/build_sequence.py (head units placed by hand, the rest of each module chunked in frequency order).",
           "modules:"]
    for m in mods:
        out.append(f"- id: {m['id']}")
        out.append(f"  title: {m['title']}")
        out.append("  units:")
        for u in m["units"]:
            out.append(f"  - id: {u['id']}")
            out.append("    items: [" + ", ".join(u["items"]) + "]")
    (ROOT / "teaching/a1/sequence.yaml").write_text("\n".join(out) + "\n", encoding="utf8")
    # vocabulary: phrases in, six ordinals to A2
    text = vocab_path.read_text(encoding="utf8").rstrip("\n").split("\n")
    a2_path = ROOT / "levels/a2/vocabulary.yaml"
    moved = []
    keep = []
    for line in text:
        mm = re.match(r"- \{id: es\.([a-z0-9.\-]+),", line)
        if mm and mm.group(1) in MOVE_TO_A2:
            moved.append(line)
        else:
            keep.append(line)
    for k, (lemma, gloss) in PHRASES.items():
        if f"id: es.phrase.{k}," not in "\n".join(keep):
            q = "'" if re.search(r"[:,#]|^[¡¿]?\W", gloss) and False else ""
            keep.append("- {id: es.phrase.%s, lemma: '%s', pos: phrase, gloss: %s, basis: judgement}" % (k, lemma.replace("'", "''"), "'" + gloss.replace("'", "''") + "'"))
    vocab_path.write_text("\n".join(keep) + "\n", encoding="utf8")
    a2_lines = [l for l in a2_path.read_text(encoding="utf8").rstrip("\n").split("\n")
                if not re.match(r"- \{id: es\.(de-nada|con-permiso)\.phrase,", l)]  # now es.phrase.* in A1
    if moved or True:
        a2 = "\n".join(a2_lines) + "\n" + "".join(l + "\n" for l in moved)
        a2_path.write_text(a2, encoding="utf8")
    print("modules", [(m["id"][-3:], len(m["units"])) for m in mods])


if __name__ == "__main__":
    sys.exit(main())
