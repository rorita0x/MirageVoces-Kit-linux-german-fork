using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;

namespace MirageVoces.Anfitrion
{
    /// <summary>
    /// Pasa a aleman lo que el mod MirageVoces entiende por si mismo (clase interna Preguntas):
    /// - las preguntas que contestan los monstruos cuando Mirage Voces en vivo no manda respuestas
    ///   ("Wo bist du?", "Ist da jemand?", "Hörst du mich?"...),
    /// - la frase de prueba: "Stimmtest starten" en vez de "activar prueba de voces",
    /// - las invocaciones con cualquier "Frase para invocar" (tambien con palabras cortas como "hol den",
    ///   que el mod de serie no tiene en cuenta: invocaria con solo nombrar al monstruo).
    /// Solo hace falta en el PC del anfitrion: es el unico que entiende lo que se dice.
    /// </summary>
    internal static class Aleman
    {
        // Sobre el texto normalizado del mod: minusculas, sin tildes ni dieresis (ö -> o), la ß se queda tal cual.
        private static readonly Dictionary<string, string[]> Patrones = new Dictionary<string, string[]>
        {
            ["Donde"] = new[]
            {
                "wo (\\w+ ){0,2}(bist|seid|steckst|steckt|bleibst|bleibt) (du|ihr)",
                "wohin (bist|seid) (du|ihr)",
            },
            ["Oir"] = new[]
            {
                "(horst|hort) (du|ihr|man) mich",
                "(kannst|konnt) (du|ihr) mich (\\w+ )?(horen|verstehen)",
                "hort mich (\\w+ )?(wer|jemand|einer|irgendwer)",
                "(verstehst|versteht) (du|ihr) mich",
            },
            ["Estado"] = new[]
            {
                "(bist|seid) (du|ihr) (\\w+ )?(okay|ok|verletzt|tot|in ordnung)",
                "(geht es|gehts|geht s) (dir|euch) gut",
                "alles (gut|okay|ok|klar) bei (dir|euch)",
                "(lebst|lebt) (du|ihr) noch",
                "ist (dir|euch) (was|etwas) passiert",
                "alles (gut|okay|ok)",
                "was ist mit dir",
            },
            ["Venir"] = new[]
            {
                "(kommst|kommt) (du|ihr)",
                "(bist|seid) (du|ihr) (unterwegs|gleich da)",
                "(folgst|folgt) (du|ihr) mir",
            },
            ["Presencia"] = new[]
            {
                "ist (da|hier|dort) (\\w+ )?(wer|jemand|einer|irgendwer|irgendjemand)",
                // solo al final ("Jemand da?"): "Hat jemand hier eine Taschenlampe?" no es buscar a alguien
                "(jemand|wer|irgendwer|irgendjemand) (da|hier|dort)(?= $)",
                "(bist|seid) (du|ihr) (noch )?(da|hier|dort)",
                "wer ist (da|dort|das)",
                "(bist du|seid ihr) das",
            },
            ["Contesta"] = new[]
            {
                "antwortet?( mir)?",
                "sag(t)? (doch |mal |endlich )?(was|etwas)",
                "meld(e)? dich",
                "meldet euch",
            },
        };

        // Mismo tamaño que los del mod (8 y 13): se sobrescriben en su sitio.
        private static readonly string[] Saludos = { "hallo", "hey", "hi", "servus", "moin", "na", "huhu", "hello" };
        private static readonly string[] Muletillas =
            { "eh", "hey", "ey", "du", "ihr", "hallo", "oh", "und", "aber", "leute", "jungs", "na", "also" };

        // Articulos: "hol den Bracken" vale igual que "hol die/das/dem Bracken" (Whisper los confunde).
        private static readonly HashSet<string> Articulos = new HashSet<string> { "den", "die", "das", "dem", "der" };

        private static Func<string, string> normalizar;
        private static Func<string, string, bool> suenaComo;

        internal static void Aplicar(Harmony harmony)
        {
            Type preguntas = AccessTools.TypeByName("MirageVoces.Preguntas")
                ?? throw new InvalidOperationException("No encuentro MirageVoces.Preguntas (¿otra version del mod?)");

            // Preguntas.Patterns es un (Intent, string[])[]: se cambian los patrones y se dejan las intenciones.
            var patrones = (Array)AccessTools.Field(preguntas, "Patterns").GetValue(null);
            for (int i = 0; i < patrones.Length; i++)
            {
                object tupla = patrones.GetValue(i);
                Type tipo = tupla.GetType();
                object intencion = tipo.GetField("Item1").GetValue(tupla);
                if (!Patrones.TryGetValue(intencion.ToString(), out var nuevos))
                {
                    throw new InvalidOperationException("Intencion desconocida en el mod: " + intencion);
                }
                patrones.SetValue(Activator.CreateInstance(tipo, intencion, nuevos), i);
            }
            Sobrescribir(preguntas, "Greetings", Saludos);
            Sobrescribir(preguntas, "Fillers", Muletillas);

            normalizar = (Func<string, string>)Delegate.CreateDelegate(typeof(Func<string, string>),
                AccessTools.Method(preguntas, "Normalize"));
            suenaComo = (Func<string, string, bool>)Delegate.CreateDelegate(typeof(Func<string, string, bool>),
                AccessTools.Method(preguntas, "SoundsLike"));

            harmony.Patch(AccessTools.Method(preguntas, "IsTestPhrase"),
                prefix: new HarmonyMethod(typeof(Aleman), nameof(EsPrueba)));
            harmony.Patch(AccessTools.Method(preguntas, "IsSummon"),
                prefix: new HarmonyMethod(typeof(Aleman), nameof(EsInvocacion)));
        }

        private static void Sobrescribir(Type tipo, string campo, string[] valores)
        {
            var actual = (string[])AccessTools.Field(tipo, campo).GetValue(null);
            for (int i = 0; i < actual.Length; i++)
            {
                actual[i] = valores[i % valores.Length];
            }
        }

        private static string[] Palabras(string norm)
        {
            return (norm ?? "").Replace("ß", "ss").Split(' ').Where(w => w.Length > 0).ToArray();
        }

        /// <summary>"Stimmtest starten" (o "Starte den Stimmtest", "Stimm-Test aktivieren"...).</summary>
        private static bool EsPrueba(string norm, ref bool __result)
        {
            string[] w = Palabras(norm);
            bool test = false, empieza = false;
            if (w.Length >= 2 && w.Length <= 6)
            {
                for (int i = 0; i < w.Length; i++)
                {
                    if (w[i].StartsWith("stimm") && (w[i].EndsWith("test") || w[i].EndsWith("tests")
                        || (i + 1 < w.Length && w[i + 1].StartsWith("test"))))
                    {
                        test = true;
                    }
                    if (w[i].StartsWith("start") || w[i].StartsWith("aktiv"))
                    {
                        empieza = true;
                    }
                }
            }
            __result = test && empieza;
            return false;
        }

        /// <summary>Las palabras de la frase para invocar, en orden (como mucho una de relleno entre medias:
        /// "hol mal den Bracken"), y justo detras el monstruo ("Ich hol den Schlüssel, Bracken" no invoca).</summary>
        private static bool EsInvocacion(string norm, string trigger, string monster, ref bool __result)
        {
            __result = false;
            string[] w = Palabras(norm);
            string[] t = Palabras(normalizar(trigger));
            string m = normalizar(monster);
            if (t.Length == 0 || m.Length == 0)
            {
                return false;   // sin frase no se invoca: nombrar al monstruo sin mas no hace nada
            }
            for (int i = 0; i < w.Length; i++)
            {
                int j = i, k = 0, saltos = 0;
                while (k < t.Length && j < w.Length)
                {
                    if (Parecida(w[j], t[k]))
                    {
                        k++;
                        j++;
                    }
                    else if (k > 0 && saltos == 0)
                    {
                        saltos++;
                        j++;
                    }
                    else
                    {
                        break;
                    }
                }
                if (k < t.Length)
                {
                    continue;
                }
                if (j < w.Length && (w[j] == m || suenaComo(w[j], m)))
                {
                    __result = true;
                    return false;
                }
            }
            return false;
        }

        private static bool Parecida(string dicha, string esperada)
        {
            if (dicha == esperada || (Articulos.Contains(dicha) && Articulos.Contains(esperada)))
            {
                return true;
            }
            // "hol" -> "hole", "holt", "holen"
            return esperada.Length >= 3 && dicha.StartsWith(esperada) && dicha.Length <= esperada.Length + 2;
        }
    }
}
