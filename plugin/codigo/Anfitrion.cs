using System;
using System.Diagnostics;
using System.IO;
using BepInEx;
using BepInEx.Configuration;
using HarmonyLib;

namespace MirageVoces.Anfitrion
{
    /// <summary>
    /// Plugin aparte, solo para el PC del anfitrion: arranca mirage_vivo.py (Whisper en vivo) cuando
    /// MirageVoces lo pide y le avisa al salir. No se sube a Thunderstore: el resto de jugadores no lo necesita.
    ///
    /// Linux (Proton): con "Python = linux" en la config del mod no arranca nada desde el juego (el juego corre
    /// dentro de Wine y no llega al Python de Linux). Deja una peticion en &lt;kit&gt;/linux/arrancar.txt y un
    /// servicio de systemd del usuario arranca mirage_vivo.py fuera (ver linux/instalar.sh).
    /// </summary>
    [BepInPlugin("lloreria.miragevoces.anfitrion", "MirageVoces Anfitrion", "1.2.0")]
    [BepInDependency("lloreria.miragevoces")]
    public class Anfitrion : BaseUnityPlugin
    {
        private static Process server;
        private static string vivoDir;
        private static string solicitud;   // Linux: el archivo de peticion que vigila systemd
        private static bool modoLinux;

        private void Awake()
        {
            var idioma = Config.Bind("General", "Idioma", "es",
                "Idioma en el que se habla en la partida: es (espanol) o de (aleman). Con 'de' el mod entiende las " +
                "preguntas, la frase de prueba ('Stimmtest starten') y las invocaciones en aleman.");
            HostBridge.Start = Start;
            HostBridge.IsRunning = IsRunning;
            HostBridge.Stop = Stop;
            if (idioma.Value.Trim().Equals("de", StringComparison.OrdinalIgnoreCase))
            {
                try
                {
                    Aleman.Aplicar(new Harmony("lloreria.miragevoces.anfitrion"));
                    Logger.LogInfo("Idioma: aleman (preguntas, Stimmtest, invocaciones).");
                }
                catch (Exception e)
                {
                    Logger.LogError("No se pudo pasar el mod a aleman: " + e);
                }
            }
            Logger.LogInfo("Listo: arrancara Whisper en vivo cuando hagas de anfitrion.");
        }

        private static void Start(string python, string script, string vivo)
        {
            vivoDir = vivo;
            var logPath = Path.Combine(vivo, "servidor.log");
            File.WriteAllText(logPath, $"--- {DateTime.Now} ---\n");
            if (python.Trim().Equals("linux", StringComparison.OrdinalIgnoreCase))
            {
                // El servidor lo arranca systemd en Linux: aqui solo se pide.
                modoLinux = true;
                solicitud = Path.Combine(Path.GetDirectoryName(script), "linux", "arrancar.txt");
                File.WriteAllText(solicitud, DateTime.Now.ToString("o"));
                return;
            }
            modoLinux = false;
            // El registro lo escribe el propio servidor: si el juego se cierra, sigue hasta guardar la sesion
            // y hacer el resumen de la noche.
            var psi = new ProcessStartInfo(python, $"-u \"{script}\" --latido 30 --log \"{logPath}\"")
            {
                WorkingDirectory = Path.GetDirectoryName(script),
                UseShellExecute = false,
                CreateNoWindow = true,
            };
            psi.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
            server = Process.Start(psi);
        }

        /// <summary>Linux: cuenta como en marcha mientras la peticion es reciente (systemd la recoge en un
        /// segundo) o mientras el servidor toca servidor_latido.txt (cada 5 s, tambien mientras carga Whisper).</summary>
        private static bool IsRunning()
        {
            if (modoLinux)
            {
                return Reciente(solicitud, 120) || Reciente(Path.Combine(vivoDir, "servidor_latido.txt"), 20);
            }
            return server != null && !server.HasExited;
        }

        /// <summary>Al cerrar el juego: le pide que guarde y se cierre solo. No se le corta: tarda unos segundos
        /// en hacer el resumen de la noche, y si se cuelga se cierra igual al dejar de recibir el latido.</summary>
        private static void Stop()
        {
            if (modoLinux)
            {
                try
                {
                    if (solicitud != null && File.Exists(solicitud)) File.Delete(solicitud);
                }
                catch { }
            }
            if (!IsRunning()) return;
            try { File.WriteAllText(Path.Combine(vivoDir, "parar.txt"), "1"); } catch { }
        }

        private static bool Reciente(string ruta, double segundos)
        {
            try
            {
                return ruta != null && File.Exists(ruta)
                    && (DateTime.UtcNow - File.GetLastWriteTimeUtc(ruta)).TotalSeconds < segundos;
            }
            catch
            {
                return false;
            }
        }
    }
}
