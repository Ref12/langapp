"""Writes grammar.yaml and functions.yaml for A2-C2 and functions.yaml for A1 (authored text, original)."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]

G = {
"a2": [
("passe-compose-avoir","Past with avoir","The usual past tense: a present form of avoir plus the past participle (parlé, fini, vendu).",["j'ai parlé","tu as fini","nous avons vendu"],None),
("passe-compose-etre","Past with être","Aller, venir, arriver, partir, naître, mourir, rester, tomber and all pronominal verbs use être, and the participle agrees with the subject.",["je suis allé","elle est allée","nous sommes partis","je me suis levée"],"Choosing the auxiliary and then agreeing the participle (or not) is a two-step decision that English does not have, and it affects spelling on every past sentence."),
("participes-irreguliers","Irregular past participles","Many common verbs have their own participle and must be learned: fait, pris, eu, été, vu, dit, mis, venu, voulu, pu.",["fait","pris","eu","été","vu","dit","mis"],None),
("passe-compose-negation","Negation in the past","In the passé composé ne ... pas wraps the auxiliary, and the participle stays after pas.",["je n'ai pas mangé","elle n'est pas venue"],None),
("imparfait","Imperfect","The imperfect describes the past as a background, a habit or a state: nous-form stem plus -ais, -ais, -ait, -ions, -iez, -aient.",["je parlais","il faisait","nous étions"],None),
("futur-simple","Simple future","The future is the infinitive plus -ai, -as, -a, -ons, -ez, -ont; common verbs have irregular stems.",["je parlerai","il sera","nous aurons","elle ira"],None),
("imperatif","Imperative","Commands use the tu, nous and vous present forms without the pronoun; -er verbs drop the s of tu.",["parle !","finissons","faites attention","ne partez pas"],None),
("direct-object-pronouns","Direct object pronouns","Me, te, le, la, l', nous, vous, les stand before the verb and replace a noun the verb acts on directly.",["je le vois","tu la connais","il nous aide"],None),
("indirect-object-pronouns","Indirect object pronouns","Me, te, lui, nous, vous, leur replace à + person and stand before the verb.",["je lui parle","il leur donne","elle me téléphone"],None),
("y-en","The pronouns y and en","Y replaces a place or à + thing; en replaces de + thing or a quantity.",["j'y vais","j'en veux","il y en a trois"],"Y and en have no English counterpart, replace whole phrases and are placed before the verb, so they need their own page."),
("partitive-negative","De after a negative","After a negative and after quantity words, un, une, du, de la and des become de.",["je n'ai pas de frère","beaucoup de gens"],None),
("comparatives","Comparing","Plus ... que, moins ... que, aussi ... que compare; meilleur and mieux are the irregular forms of good and well.",["plus grand que","moins cher","aussi vite","meilleur"],None),
("superlatives","The most","Le plus, la plus, les plus and le moins make the superlative; the adjective keeps its place.",["le plus grand","la meilleure","c'est le moins cher"],None),
("adverbs-ment","Adverbs in -ment","Many adverbs add -ment to the feminine adjective; some have their own (bien, vite, mal).",["lentement","heureusement","bien","vite"],None),
("depuis-pendant","Duration words","Depuis is for something still going on, pendant for a stretch of time, il y a for ago.",["j'habite ici depuis deux ans","pendant une heure","il y a trois jours"],None),
("venir-de","Recent past with venir de","Venir de plus an infinitive says something has just happened.",["je viens de manger","elle vient d'arriver"],None),
("etre-en-train-de","Being in the middle of doing","Être en train de plus an infinitive says an action is in progress.",["je suis en train de lire"],None),
("ordinal-numbers","Ordinal numbers","Add -ième to the number (deuxième, troisième) except premier and première.",["premier","deuxième","vingtième"],None),
("numbers-100-plus","Big numbers","Cent, mille and million follow regular patterns; mille never takes s and cent takes s only when round and final.",["cent","deux cents","mille","un million"],None),
("relative-qui-que","Qui and que","Qui replaces a subject and que replaces an object; que becomes qu' before a vowel.",["l'homme qui parle","le livre que j'ai lu"],None),
("interrogative-inversion","Question inversion","In careful French the verb comes before the pronoun with a hyphen, and a -t- appears when two vowels meet.",["Parlez-vous anglais ?","A-t-il faim ?"],None),
("pronominal-passe","Pronominal verbs in the past","Pronominal verbs form the passé composé with être, and the participle agrees with the reflexive pronoun when it is the direct object.",["elle s'est levée","ils se sont vus"],None),
("negation-expressions","More negative words","Ne ... jamais, ne ... rien, ne ... personne, ne ... plus and ne ... que wrap the verb; personne and rien can also begin a sentence.",["je ne mange jamais de viande","il n'y a personne","je n'ai plus faim"],None),
("quel-lequel","Which one","Quel agrees with its noun (quel, quelle, quels, quelles); lequel replaces a noun already named.",["quelle heure est-il ?","quel jour","lequel ?"],None),
("possessives-pronouns","Possessive pronouns","Le mien, le tien, le sien, le nôtre, le vôtre, le leur replace a noun with its possessive.",["le mien","la tienne","les nôtres"],None),
("tout-adjective","Tout","Tout, toute, tous, toutes means all, every or whole and agrees with its noun.",["tous les jours","toute la journée","tout le monde"],None),
("si-present","Simple conditions with si","Si plus the present, then the present, the future or the imperative.",["si tu veux, on y va","s'il pleut, je reste"],None),
("modal-past","Modals in the past","Devoir, pouvoir and vouloir in the passé composé say that you had to, managed to or wanted to.",["j'ai dû partir","il a pu venir"],None),
("savoir-connaitre","Savoir or connaître","Savoir is for facts and skills, connaître for people and places you know.",["je sais nager","je connais Paris"],None),
("prepositions-time","Prepositions of time","À for the time, en for months and years, dans for a future point, de ... à for a range.",["à huit heures","en juin","dans une semaine"],None),
("jouer-faire-de","Sports and instruments","Jouer à for games and sports, jouer de for instruments, faire de for activities.",["jouer au football","jouer du piano","faire du sport"],None),
],
"b1": [
("passe-compose-vs-imparfait","Passé composé or imparfait","The passé composé reports events that happened and are finished; the imperfect sets the scene or a habit; stories use both together.",["il pleuvait quand je suis sorti","j'ai ouvert la porte"],"Choosing between them is a matter of how the speaker views the event, not of the verb, and it drives the whole logic of storytelling."),
("plus-que-parfait","Past perfect","The pluperfect (avoir or être in the imperfect plus the participle) says something had already happened.",["j'avais fini","elle était partie"],None),
("conditionnel-present","Conditional","Future stem plus imperfect endings: politeness, wishes, advice and unreal conditions.",["je voudrais","tu pourrais","il serait"],None),
("si-conditionnel","If clauses with the conditional","Si plus the imperfect pairs with the conditional for unreal present situations.",["si j'avais le temps, je voyagerais"],None),
("subjonctif-present","Present subjunctive","After il faut que, vouloir que, avoir peur que and similar, the verb takes the subjunctive: ils-form stem plus -e, -es, -e, -ions, -iez, -ent.",["il faut que je parte","je veux que tu viennes","bien que"],"The subjunctive is triggered by what the main clause means and requires its own forms, and learners must decide when it is needed."),
("subjonctif-irregulier","Irregular subjunctives","Être, avoir, aller, faire, pouvoir, savoir and vouloir have irregular subjunctive stems.",["que je sois","que tu aies","qu'il aille","que nous fassions"],None),
("pronoms-doubles","Two pronouns together","Order before the verb: me/te/nous/vous, then le/la/les, then lui/leur, then y, then en.",["je te le donne","il nous en parle"],None),
("relatifs-dont-ou","Dont and où","Dont replaces de + noun; où replaces a place or a time.",["le film dont je parle","le jour où je suis arrivé"],None),
("gerondif","Gerund","En plus the present participle says how or while.",["en marchant","en parlant"],None),
("participe-present","Present participle","The -ant form describes an action happening at the same time or gives a reason.",["voyant","ayant mangé"],None),
("passif","Passive voice","Être plus the participle (agreeing with the subject) and par for the agent; French often prefers on or a pronominal verb.",["la porte est fermée","il a été vu"],None),
("discours-indirect","Reported speech","Dire que and demander si report words; tenses move back as in English.",["il dit qu'il vient","elle a demandé si j'étais prêt"],None),
("accord-participe","Participle agreement with avoir","With avoir the participle agrees with a direct object that comes before the verb.",["la lettre que j'ai écrite","les fleurs qu'il a achetées"],"The rule depends on where the object stands, which is invisible when the participle sounds the same, so it needs its own page."),
("futur-anterieur","Future perfect","Future of avoir or être plus participle: something done before a future moment.",["quand j'aurai fini","il sera parti"],None),
("expression-cause-but","Cause and purpose","Parce que, car, puisque, comme for cause; pour, afin de for purpose; grâce à and à cause de with nouns.",["parce que","pour que","à cause de"],None),
("opposition-concession","Contrast","Mais, pourtant, cependant, bien que and même si.",["pourtant","même si"],None),
("pronoms-demonstratifs","Demonstrative pronouns","Celui, celle, ceux, celles, ceci, cela, ça.",["celui-ci","celle que j'aime"],None),
("indefinis","Indefinite words","Quelqu'un, quelque chose, chacun, plusieurs, certains, n'importe.",["quelqu'un","chacun","plusieurs"],None),
("pronoms-relatifs-prepositions","Relatives after prepositions","Avec qui, pour lequel, chez qui, auquel.",["la personne avec qui je travaille"],None),
("mise-en-relief","Emphasis","C'est ... qui and c'est ... que highlight one part of a sentence.",["c'est moi qui ai raison"],None),
("causatif-faire","Faire plus infinitive","Faire plus infinitive says to have something done or to make someone do something.",["je fais réparer ma voiture"],None),
("verbes-prepositions","Verbs and prepositions","Many verbs take à or de before an infinitive or a noun and must be learned together.",["commencer à","décider de","penser à","parler de"],None),
("negation-restrictive","Ne ... que","Ne ... que means only.",["je n'ai que dix euros"],None),
("futur-proche-passe","Past of the near future","Aller in the imperfect plus infinitive: was going to.",["j'allais partir"],None),
("pronoms-possessifs-emphase","Emphatic possessive","À moi, à toi and the like say whose something is.",["c'est à moi"],None),
("conditionnel-passe","Past conditional","Would have: conditional of avoir or être plus participle.",["j'aurais voulu","il serait venu"],None),
("subordonnees-temps","Time clauses","Quand, lorsque, dès que, après que, avant que, pendant que.",["dès que tu arrives","avant qu'il parte"],None),
("quantificateurs","Quantifiers","Chaque, quelques, plusieurs, la plupart de, peu de.",["la plupart des gens"],None),
("registres","Informal and formal speech","Spoken French drops ne, uses on and ça; written French keeps the full forms.",["je sais pas","ça va ?"],None),
("enchainement-discours","Linking ideas","D'abord, ensuite, puis, enfin, en effet, par contre.",["d'abord","enfin"],None),
],
"b2": [
("subjonctif-passe","Past subjunctive","Subjunctive of avoir or être plus participle.",["qu'il soit venu","bien que j'aie fini"],None),
("concordance-temps","Sequence of tenses","How tenses line up between main and subordinate clauses in reported speech and conditions.",["il a dit qu'il viendrait"],"Sequencing combines many tenses and shifts of viewpoint, so it needs a worked page rather than a rule line."),
("conditionnel-nuance","Conditional for nuance","The conditional reports unconfirmed information and softens requests.",["il y aurait des retards","pourriez-vous"],None),
("gerondif-participe","Participle and gerund contrast","Present participle describes a noun; gerund describes the verb's manner.",["un homme parlant","en parlant"],None),
("pronoms-relatifs-composes","Compound relatives","Lequel and its forms after prepositions, auquel, duquel, ce dont, ce que.",["ce dont j'ai besoin","la raison pour laquelle"],None),
("passif-avance","Passive and its alternatives","Se faire plus infinitive, se voir, on, and pronominal passives.",["cela se dit","il s'est fait voler"],None),
("expression-hypothese","Hypothesis","À condition que, au cas où, à moins que, supposons que.",["à moins qu'il ne vienne","au cas où"],None),
("expression-concession","Concession","Quoique, bien que, quel que soit, tout ... que.",["quoi qu'il en soit"],None),
("nominalisation","Nominalisation","Turning verbs and adjectives into nouns for formal writing.",["la décision","l'arrivée"],None),
("discours-rapporte-avance","Advanced reported speech","Reporting commands, questions and exclamations with tense and pronoun shifts.",["il m'a demandé ce que je faisais"],None),
("articulateurs","Discourse connectors","Certes, toutefois, en revanche, ainsi, d'ailleurs.",["en revanche","d'ailleurs"],None),
("mise-en-relief-avancee","Cleft constructions","Ce qui ... c'est, ce que ... c'est, et dislocation.",["ce qui m'intéresse, c'est le sens"],None),
("negation-litteraire","Formal negation","Ne ... ni ... ni, ne ... guère, aucun, nul.",["ni l'un ni l'autre"],None),
("infinitif-passe","Past infinitive","Après avoir plus participle for an action before another.",["après avoir mangé"],None),
("accord-participe-avance","Difficult participle agreement","Agreement with en, with fait, and with pronominal verbs followed by an object.",["elle s'est lavé les mains"],None),
("adjectifs-verbaux","Verbal adjectives","-ant adjectives that agree, unlike participles.",["une histoire amusante"],None),
("pronoms-indefinis-avances","Advanced indefinites","Quiconque, n'importe qui, quelconque, autrui.",["n'importe quoi"],None),
("subjonctif-vs-indicatif","Subjunctive or indicative","Verbs that take either with a change of meaning, like penser que and ne pas penser que.",["je pense qu'il vient","je ne pense pas qu'il vienne"],None),
("temps-narratifs","Narrative tenses","Mixing imperfect, passé composé and the present of narration.",["le récit au présent"],None),
("causalite-consequence","Cause and consequence","Si bien que, de sorte que, tellement ... que, tant de ... que.",["tellement fatigué que"],None),
("expressions-idiomatiques","Fixed expressions","Idioms that cannot be built from their parts.",["avoir le cafard","poser un lapin"],None),
("restriction-exception","Restriction and exception","Sauf, excepté, hormis, seulement, uniquement.",["sauf si"],None),
("ponctuation-ecrit","Written French","Formal punctuation and paragraph logic.",["en conclusion"],None),
("anaphore","Referring back","Ce dernier, celui-ci, ce, cela used to avoid repetition.",["ce dernier"],None),
("prepositions-avancees","Advanced prepositions","Compound prepositions such as au sujet de, à l'égard de, en dépit de.",["en dépit de"],None),
],
"c1": [
("passe-simple","Passé simple (recognition)","The literary past of narration: read it, do not use it in speech.",["il parla","ils finirent","elle fut"],"It is the standard tense of written narration, so a reader meets it in every novel while it has no use in speech."),
("subjonctif-imparfait","Imperfect subjunctive (recognition)","Formal and literary subjunctive after a past main verb: read it.",["qu'il vînt","il fallait qu'il partît"],None),
("plus-que-parfait-subjonctif","Pluperfect subjunctive (recognition)","Literary substitute for the past conditional.",["il eût fallu"],None),
("participes-absolus","Absolute participle clauses","A participle clause with its own subject frames the main clause.",["le temps aidant","cela dit"],None),
("inversion-stylistique","Stylistic inversion","Subject after verb for formal effect.",["peut-être viendra-t-il","ainsi parlait-il"],None),
("structures-emphase","Rhetorical emphasis","Repetition, enumeration, litotes and understatement.",["ce n'est pas rien"],None),
("conjonctions-formelles","Formal conjunctions","Néanmoins, tandis que, alors que, d'autant que.",["d'autant plus que"],None),
("subjonctif-avance","Advanced subjunctive","Subjunctive in relatives, after superlatives and in concessive structures.",["le seul qui puisse"],None),
("modalisation","Hedging and stance","Il semble que, apparemment, vraisemblablement.",["il semblerait que"],None),
("registres-avances","Register and tone","Adjusting vocabulary and structures to formal, neutral and familiar settings.",["tutoyer","vouvoyer"],None),
("figures-style","Figures of speech","Metaphor, metonymy and comparisons in text.",["une pluie de"],None),
("ellipse","Ellipsis and compression","Newspaper and note style: leaving out verbs and articles.",["cas unique en France"],None),
("derivation","Word formation","Prefixes and suffixes: re-, dé-, in-, -ment, -tion, -able.",["défaire","impensable"],None),
("tournures-impersonnelles","Impersonal constructions","Il est question de, il s'agit de, il convient de.",["il s'agit de"],None),
("discours-argumentatif","Argumentative writing","Thesis, antithesis, concession, conclusion.",["en somme"],None),
],
"c2": [
("passe-anterieur","Passé antérieur (recognition)","Literary compound past: eut parlé.",["il eut fini"],None),
("conditionnel-litteraire","Literary conditional","The second form of the past conditional (eût).",["il eût été"],None),
("ordre-mots-litteraire","Literary word order","Fronting and inversion in written style.",["telle fut sa décision"],None),
("niveaux-langue","Slang and verlan","Everyday slang, verlan and texting spellings: recognition.",["meuf","relou","chelou"],"Verlan and texting spellings follow reversal and clipping patterns that are not in any dictionary and need a short explanation."),
("proverbes","Proverbs and sayings","Fixed phrases with their own grammar.",["à bon entendeur salut"],None),
("nuances-lexicales","Fine lexical nuance","Near-synonyms and their register and collocations.",["entendre / écouter"],None),
("syntaxe-complexe","Long sentences","Embedded clauses and parenthetical structures in formal prose.",["dont la portée"],None),
("variantes-regionales","Regional varieties","France, Quebec, Belgium, Switzerland and Africa: differences in vocabulary and usage.",["char / voiture","septante"],None),
("ecriture-professionnelle","Professional writing","Letters, reports and formal formulas.",["je vous prie d'agréer"],None),
("traduction-nuance","Translation and nuance","Faux amis and equivalents.",["actuellement","éventuellement"],None),
],
}

F = {
"a1": ["Greet people and say goodbye","Introduce yourself and say how you are","Say your name, age and nationality","Spell your name and read the French alphabet","Say where you live and where you are from","Count to 100 and use numbers for prices and phone numbers","Talk about your family and friends","Describe people and things with simple adjectives","Say the time, the day and the date","Describe your daily routine","Name foods and drinks and order in a café","Ask the way and name places in town","Say what you like and dislike","Ask simple questions and answer yes or no","Buy things and ask the price","Talk about the weather","Say what you are going to do"],
"a2": ["Talk about the past with the passé composé","Describe the past with the imperfect","Make plans and talk about the future","Give and follow simple instructions","Compare people, places and things","Shop for clothes, food and tickets","Book a room, a table or a train","Describe your health and see a doctor","Talk about hobbies, sports and weekends","Describe your home and neighbourhood","Say how long and how often","Understand short messages and notices","Leave a simple message or invitation","Use object pronouns in simple sentences"],
"b1": ["Tell a story using the past tenses together","Give opinions and reasons","Talk about work, studies and career plans","Describe experiences and ambitions","Make hypotheses with the conditional","Follow the main points of news and shows","Complain, negotiate and solve problems when travelling","Write a letter or an email with a clear structure","Report what someone said","Explain a cause or a consequence"],
"b2": ["Argue a point of view and respond to counterarguments","Understand long texts and films with few clues","Express wishes, doubts and feelings with the subjunctive","Write structured essays and reports","Handle formal and informal registers","Discuss social, cultural and technical subjects","Summarise and compare sources","Use connectors to build coherent discourse"],
"c1": ["Understand demanding, long texts and implied meaning","Express yourself fluently without searching for words","Use language flexibly for social and professional purposes","Produce clear, well-structured, detailed text on complex subjects","Read literary French including the passé simple","Recognise idioms and register shifts"],
"c2": ["Understand virtually everything heard or read","Summarise from several sources with coherent reasoning","Express yourself precisely with fine shades of meaning","Read specialist and literary texts with ease"],
}


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    head = "# Grammar for the level. concept: true marks items that need a longer explanation than one line.\n" if "grammar" in path.name else "# What the learner can do at this level.\n"
    path.write_text(head + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200), encoding="utf8")


for lvl, rows in G.items():
    out = []
    for slug, name, explain, forms, reason in rows:
        row = {"id": f"fr.{lvl}.{slug}", "name": name, "explain": explain, "forms": forms}
        if reason:
            row["concept"] = True
            row["concept_reason"] = reason
        out.append(row)
    dump(ROOT / "levels" / lvl / "grammar.yaml", out)
for lvl, rows in F.items():
    dump(ROOT / "levels" / lvl / "functions.yaml", [{"id": f"fr.{lvl}.f{i + 1:02d}", "can_do": t} for i, t in enumerate(rows)])
print({k: len(v) for k, v in G.items()}, {k: len(v) for k, v in F.items()})
