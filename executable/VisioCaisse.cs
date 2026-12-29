// VisioCaisse.exe - par Reda OUZIDANE
// Un seul bouton. La premiere fois, il installe tout ce qu'il faut, sans internet et sans droits d'administrateur. Ensuite, il ouvre la station.
// Il la relance si elle s'arrete toute seule, et reste discret pres de l'horloge.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Management;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("VisioCaisse")]
[assembly: AssemblyDescription("Controle des defauts de carrosserie")]
[assembly: AssemblyProduct("VisioCaisse")]
[assembly: AssemblyCompany("Reda OUZIDANE")]
[assembly: AssemblyCopyright("Reda OUZIDANE, 2026")]
[assembly: AssemblyVersion("3.0.0.0")]
[assembly: AssemblyFileVersion("3.0.0.0")]

/// <summary>Un arrêt expliqué à l'utilisateur.</summary>
class Arret : Exception { public Arret(string m) : base(m) { } }

/// <summary>Les dossiers. VISIOCAISSE_ESSAI déplace tout dans un dossier d'essai : ni bureau, ni registre, ni navigateur.</summary>
static class Lieux
{
    public static readonly string Essai = Environment.GetEnvironmentVariable("VISIOCAISSE_ESSAI") ?? "";
    public static readonly string Racine = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
    public static readonly string Exe = Application.ExecutablePath;
    public static readonly string Station = Path.Combine(Racine, "station");
    public static readonly string Paquet = Path.Combine(Racine, "composants\\windows.zip");
    public static readonly string Fiche = Path.Combine(Racine, "composants\\windows.txt");
    public static readonly string Local = Essai != "" ? Path.Combine(Essai, "local") : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "VisioCaisse");
    public static readonly string Bureau = Essai != "" ? Path.Combine(Essai, "bureau") : Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
    public static readonly string Demarrage = Essai != "" ? Path.Combine(Essai, "demarrage") : Environment.GetFolderPath(Environment.SpecialFolder.Startup);
    static string donnees;
    /// <summary>Comptes, réglages, photos et vidéos : à côté du programme, pour les voir et les déplacer avec lui. Dossier protégé : dans le profil de l'utilisateur.</summary>
    public static string Donnees
    {
        get
        {
            if (donnees == null)
            {
                donnees = Path.Combine(Racine, "mes-donnees");
                try { Directory.CreateDirectory(donnees); string t = Path.Combine(donnees, "essai.tmp"); File.WriteAllText(t, "x"); File.Delete(t); }
                catch (Exception) { donnees = Path.Combine(Local, "mes-donnees"); Directory.CreateDirectory(donnees); }
            }
            return donnees;
        }
    }
    public static string Config { get { return Path.Combine(Donnees, "config.json"); } }
    public static string Journal { get { return Path.Combine(Donnees, "journal.txt"); } }
}

/// <summary>Le moteur de la station : Python et ses bibliothèques, livrés dans composants\windows.zip.</summary>
static class Moteur
{
    public static string Id, Empreinte; static long taille;
    public static string Dossier { get { return Path.Combine(Lieux.Local, "moteur-" + Id); } }
    public static string Python { get { return Path.Combine(Dossier, "python.exe"); } }
    public static string Nvidia { get { return Path.Combine(Lieux.Local, "nvidia-" + Id); } }
    public static bool Pret { get { return File.Exists(Path.Combine(Dossier, "pret.txt")) && File.Exists(Python); } }

    public static void Lire()
    {
        if (!Directory.Exists(Lieux.Station) || !File.Exists(Path.Combine(Lieux.Station, "main.py")) || !File.Exists(Lieux.Fiche))
            throw new Arret("Il manque des fichiers à côté de VisioCaisse.\n\nSi vous l'avez ouvert depuis le fichier ZIP : clic droit sur le ZIP, puis « Extraire tout ». Ouvrir ensuite VisioCaisse dans le dossier extrait.");
        string[] l = File.ReadAllLines(Lieux.Fiche); Empreinte = l[0].Trim(); taille = long.Parse(l[1].Trim()); Id = Empreinte.Substring(0, 10);
    }

    /// <summary>Sort tous les fichiers, sur quatre fils. Le dossier ne prend son vrai nom qu'à la fin : une coupure de courant ne laisse jamais un moteur à moitié installé.</summary>
    public static void Installer(Action<string, double> dire)
    {
        if (!File.Exists(Lieux.Paquet)) throw new Arret("Le fichier composants\\windows.zip est absent : extraire de nouveau tout le ZIP.");
        Directory.CreateDirectory(Lieux.Local); long libre = new DriveInfo(Path.GetPathRoot(Lieux.Local)).AvailableFreeSpace;
        if (libre < taille + 1500000000L) throw new Arret("Il faut " + Math.Ceiling((taille + 1500000000L) / 1e9) + " Go libres sur le disque " + Path.GetPathRoot(Lieux.Local) + " ; il en reste " + Math.Floor(libre / 1e9) + ". Libérer de la place, puis recommencer.");
        dire("Vérification des composants", .01);
        using (SHA256 h = SHA256.Create()) using (FileStream f = new FileStream(Lieux.Paquet, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20))
            if (BitConverter.ToString(h.ComputeHash(f)).Replace("-", "").ToLowerInvariant() != Empreinte) throw new Arret("Le fichier composants\\windows.zip est abîmé : copier de nouveau le dossier VisioCaisse, ou extraire de nouveau le ZIP.");
        string tmp = Dossier + ".tmp"; Effacer(tmp); Effacer(Dossier); Directory.CreateDirectory(tmp); string racine = Path.GetFullPath(tmp) + "\\";
        int suivant = -1; long fait = 0; Exception panne = null; Thread[] fils = new Thread[4];
        for (int k = 0; k < fils.Length; k++)
        {
            fils[k] = new Thread(delegate()
            {
                try
                {
                    using (FileStream f = new FileStream(Lieux.Paquet, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 16)) using (ZipArchive z = new ZipArchive(f, ZipArchiveMode.Read, false, Encoding.UTF8))
                    {
                        int n; IList<ZipArchiveEntry> l = z.Entries;
                        while (panne == null && (n = Interlocked.Increment(ref suivant)) < l.Count)
                        {
                            ZipArchiveEntry e = l[n]; string ou = Path.GetFullPath(Path.Combine(tmp, e.FullName.Replace('/', '\\')));
                            if (!ou.StartsWith(racine, StringComparison.OrdinalIgnoreCase)) throw new Arret("Le fichier des composants est incorrect.");
                            if (e.FullName.EndsWith("/")) { Directory.CreateDirectory(ou); continue; }
                            Directory.CreateDirectory(Path.GetDirectoryName(ou)); e.ExtractToFile(ou, true);
                            dire("Installation des composants", .03 + .85 * Interlocked.Add(ref fait, e.Length) / Math.Max(1, taille));
                        }
                    }
                }
                catch (Exception x) { panne = panne ?? x; }
            });
            fils[k].IsBackground = true; fils[k].Start();
        }
        foreach (Thread f in fils) f.Join();
        if (panne != null) { Effacer(tmp); throw panne is Arret ? panne : new Arret("Installation impossible : " + panne.Message); }
        dire("Essai des composants", .9); string reponse;
        if (Executer(Path.Combine(tmp, "python.exe"), "-X utf8 -c \"import cv2, numpy, fastapi, uvicorn, openpyxl, zxingcpp, openvino, torch, torchvision, pypylon, viva_genicam, segno, cryptography; print('pret')\"", 240, out reponse) != 0 || !reponse.Contains("pret"))
        {
            File.AppendAllText(Lieux.Journal, "\r\n[installation] " + reponse + "\r\n"); Effacer(tmp);
            throw new Arret(reponse.Contains("cv2") ? "Il manque les composants vidéo de Windows (Media Foundation).\n\nWindows 10 ou 11 « N » : Paramètres, Applications, Fonctionnalités facultatives, ajouter « Media Feature Pack ».\nWindows Server : dans PowerShell administrateur, taper Install-WindowsFeature Server-Media-Foundation.\n\nRedémarrer l'ordinateur, puis rouvrir VisioCaisse." : "Un composant ne se charge pas. Le détail est dans le journal :\n" + Lieux.Journal);
        }
        for (int k = 0; ; k++) { try { Directory.Move(tmp, Dossier); break; } catch (IOException) { if (k > 20) throw new Arret("L'antivirus bloque le dossier du moteur. Attendre une minute, puis rouvrir VisioCaisse."); Thread.Sleep(500); } }
        File.WriteAllText(Path.Combine(Dossier, "pret.txt"), DateTime.Now.ToString("s"));
        foreach (string d in Directory.GetDirectories(Lieux.Local)) { string n = Path.GetFileName(d); if ((n.StartsWith("moteur-") || n.StartsWith("nvidia-")) && !n.EndsWith("-" + Id)) Effacer(d); }  // les moteurs des anciennes versions
    }

    public static void Effacer(string d) { for (int k = 0; k < 4 && Directory.Exists(d); k++) try { Directory.Delete(d, true); } catch (Exception) { Thread.Sleep(400); } }

    public static int Executer(string exe, string arguments, int secondes, out string reponse)
    {
        ProcessStartInfo i = new ProcessStartInfo(exe, arguments) { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true, StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8, WorkingDirectory = Path.GetDirectoryName(exe) };
        i.EnvironmentVariables.Remove("PYTHONPATH"); i.EnvironmentVariables.Remove("PYTHONHOME"); i.EnvironmentVariables["PYTHONNOUSERSITE"] = "1"; StringBuilder b = new StringBuilder();
        using (Process p = new Process { StartInfo = i })
        {
            DataReceivedEventHandler lire = delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) lock (b) b.AppendLine(e.Data); };
            p.OutputDataReceived += lire; p.ErrorDataReceived += lire; p.Start(); p.BeginOutputReadLine(); p.BeginErrorReadLine();
            if (!p.WaitForExit(secondes * 1000)) { try { p.Kill(); } catch (Exception) { } reponse = b + "\ntrop long"; return -1; }
            p.WaitForExit(); reponse = b.ToString(); return p.ExitCode;
        }
    }

    // ---------- carte graphique NVIDIA, au choix ----------
    public static bool CarteNvidia { get { return File.Exists(Path.Combine(Environment.SystemDirectory, "nvidia-smi.exe")); } }
    public static bool NvidiaPret { get { return File.Exists(Path.Combine(Nvidia, "pret.txt")); } }
    static string VersionTorch(string paquets) { try { Match m = Regex.Match(File.ReadAllText(Path.Combine(paquets, "torch\\version.py")), "__version__ = '([^']+)'"); return m.Success ? m.Groups[1].Value : ""; } catch (Exception) { return ""; } }

    /// <summary>Les outils NVIDIA d'une ancienne station, s'ils ont la même version : pas besoin de les télécharger encore.</summary>
    public static bool ReprendreNvidia(string ancienne, Action<string, double> dire)
    {
        string p = Path.Combine(ancienne, "env\\Lib\\site-packages"), v = VersionTorch(p), ici = VersionTorch(Path.Combine(Dossier, "Lib\\site-packages"));
        if (!CarteNvidia || NvidiaPret || !v.Contains("+cu") || v.Split('+')[0] != ici.Split('+')[0]) return false;
        List<string> l = Directory.GetDirectories(p).Where(d => Regex.IsMatch(Path.GetFileName(d), "^(torch|torchvision|torchgen|functorch|cuda|nvidia|cuda_[a-z0-9_]+|nvidia_[a-z0-9_]+)(-|$)")).ToList(); string tmp = Nvidia + ".tmp"; Effacer(tmp); Effacer(Nvidia); long total = l.Sum(d => Copie.Taille(d)), fait = 0;
        if (new DriveInfo(Path.GetPathRoot(Lieux.Local)).AvailableFreeSpace < total + 3000000000L) return false;
        foreach (string d in l) Copie.Dossier(d, Path.Combine(tmp, Path.GetFileName(d)), true, delegate(long n) { fait += n; dire("Reprise des outils de la carte NVIDIA", (double)fait / Math.Max(1, total)); });
        return Nvidia_fini(tmp);
    }

    /// <summary>Une station déjà reprise, mais sans ses outils NVIDIA : essayer encore, une seule fois par version.</summary>
    public static void RattraperNvidia(Action<string, double> dire)
    {
        if (!CarteNvidia || NvidiaPret || File.Exists(Nvidia + ".non.txt")) return;
        string a = Ancienne.Reprise(); if (a == "") return;
        bool bon = false; try { bon = ReprendreNvidia(a, dire); } catch (Exception) { }  // sans eux, la station marche sur le processeur
        if (!bon) try { File.WriteAllText(Nvidia + ".non.txt", DateTime.Now.ToString("s")); } catch (Exception) { }
    }

    public static bool TelechargerNvidia(Action<string, double> dire)
    {
        string v = VersionTorch(Path.Combine(Dossier, "Lib\\site-packages")).Split('+')[0], tmp = Nvidia + ".tmp", r; Effacer(tmp); Effacer(Nvidia); dire("Téléchargement des outils NVIDIA : 5 à 30 minutes, la station marche pendant ce temps", .1);
        string voulus = string.Join(" ", File.ReadAllLines(Path.Combine(Lieux.Station, "requirements-nvidia.txt")).Where(x => !x.StartsWith("#")).Select(x => x.Trim()).ToArray());
        if (Executer(Python, "-m pip install --disable-pip-version-check --no-deps --target \"" + tmp + "\" " + voulus, 5400, out r) != 0) { File.AppendAllText(Lieux.Journal, "\r\n[nvidia] " + r + "\r\n"); Effacer(tmp); return false; }
        return Nvidia_fini(tmp);
    }

    /// <summary>Les dossiers où sont les bibliothèques NVIDIA : PyTorch les cherche dans le chemin de Windows.</summary>
    public static string CheminNvidia(string dossier)
    {
        string d = Path.Combine(dossier, "nvidia"); if (!Directory.Exists(d)) return "";
        return string.Concat(Directory.GetFiles(d, "*.dll", SearchOption.AllDirectories).Select(f => Path.GetDirectoryName(f)).Distinct().Select(x => x + ";").ToArray());
    }

    static bool Nvidia_fini(string tmp)
    {
        string r; bool bon = Executer(Python, "-X utf8 -c \"import os, sys; os.environ['PATH'] = r'" + CheminNvidia(tmp) + "' + os.environ['PATH']; sys.path.insert(0, r'" + tmp + "'); import torch, torchvision; print('cuda' if torch.cuda.is_available() else 'non')\"", 240, out r) == 0 && r.Contains("cuda");
        if (!bon) { File.AppendAllText(Lieux.Journal, "\r\n[nvidia] " + r + "\r\n"); Effacer(tmp); return false; }
        for (int k = 0; ; k++) { try { Directory.Move(tmp, Nvidia); break; } catch (IOException) { if (k > 20) return false; Thread.Sleep(500); } }
        File.WriteAllText(Path.Combine(Nvidia, "pret.txt"), DateTime.Now.ToString("s")); return true;
    }
}

static class Copie
{
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern bool CreateHardLink(string nouveau, string existant, IntPtr a);
    public static long Taille(string d) { long t = 0; foreach (FileInfo f in new DirectoryInfo(d).EnumerateFiles("*", SearchOption.AllDirectories)) t += f.Length; return t; }
    /// <summary>lier : des bibliothèques, jamais modifiées. Un lien ne prend pas de place, et le fichier reste si l'ancien dossier est effacé. Les données de l'utilisateur sont toujours de vraies copies.</summary>
    public static void Dossier(string de, string vers, bool lier, Action<long> dire)
    {
        Directory.CreateDirectory(vers);
        foreach (string f in Directory.GetFiles(de)) { FileInfo i = new FileInfo(f); string n = Path.Combine(vers, i.Name); if (!lier || !CreateHardLink(n, f, IntPtr.Zero)) File.Copy(f, n, true); dire(i.Length); }
        foreach (string d in Directory.GetDirectories(de)) if ((File.GetAttributes(d) & FileAttributes.ReparsePoint) == 0) Dossier(d, Path.Combine(vers, Path.GetFileName(d)), lier, dire);
    }
}

/// <summary>L'ancienne station de cet ordinateur : ses comptes, ses réglages et son historique passent dans la nouvelle. L'ancienne reste intacte.</summary>
static class Ancienne
{
    const string CLE = "Software\\VisioCaisse";
    static bool Bonne(string d) { return !string.IsNullOrEmpty(d) && Directory.Exists(Path.Combine(d, "donnees")) && File.Exists(Path.Combine(d, "config.json")) && !string.Equals(Path.GetFullPath(d).TrimEnd('\\'), Path.GetFullPath(Lieux.Donnees).TrimEnd('\\'), StringComparison.OrdinalIgnoreCase); }

    public static string Chercher()
    {
        List<string> l = new List<string>();
        if (Lieux.Essai != "") l.Add(Environment.GetEnvironmentVariable("VISIOCAISSE_ANCIENNE"));
        else
        {
            try { using (Microsoft.Win32.RegistryKey k = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(CLE)) if (k != null) l.Add(k.GetValue("donnees") as string); } catch (Exception) { }
            string c = Raccourci.Cible(Path.Combine(Lieux.Bureau, "VisioCaisse.lnk")); if (c != "") { string d = Path.GetDirectoryName(c); l.Add(d); l.Add(Path.Combine(d, "station")); l.Add(Path.Combine(d, "mes-donnees")); }
        }
        return l.FirstOrDefault(Bonne) ?? "";
    }
    /// <summary>Le dossier de l'ancienne station, si elle a été reprise.</summary>
    public static string Reprise()
    {
        if (Lieux.Essai != "") return Environment.GetEnvironmentVariable("VISIOCAISSE_REPRISE") ?? "";
        try { using (Microsoft.Win32.RegistryKey k = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(CLE)) return k == null ? "" : k.GetValue("reprise") as string ?? ""; } catch (Exception) { return ""; }
    }
    public static void Retenir() { if (Lieux.Essai == "") try { using (Microsoft.Win32.RegistryKey k = Microsoft.Win32.Registry.CurrentUser.CreateSubKey(CLE)) k.SetValue("donnees", Lieux.Donnees); } catch (Exception) { } }

    public static void Reprendre(string d, Action<string, double> dire)
    {
        string de = Path.Combine(d, "donnees"), vers = Path.Combine(Lieux.Donnees, "donnees"), tmp = vers + ".tmp"; long total = Copie.Taille(de), fait = 0;
        if (new DriveInfo(Path.GetPathRoot(Lieux.Donnees)).AvailableFreeSpace < total + 2000000000L) throw new Arret("Pas assez de place pour reprendre l'historique de l'ancienne station (" + Math.Ceiling(total / 1e9) + " Go).");
        Moteur.Effacer(tmp); Copie.Dossier(de, tmp, false, delegate(long n) { fait += n; dire("Reprise des comptes, photos et vidéos", (double)fait / Math.Max(1, total)); });
        Directory.Move(tmp, vers); File.Copy(Path.Combine(d, "config.json"), Lieux.Config, true);
        if (Lieux.Essai == "") try { using (Microsoft.Win32.RegistryKey k = Microsoft.Win32.Registry.CurrentUser.CreateSubKey(CLE)) k.SetValue("reprise", Path.GetFullPath(d).TrimEnd('\\')); } catch (Exception) { }  // l'ancien DEMARRER.bat ouvre alors cette station : un seul historique
    }
}

static class Raccourci
{
    static object Shell(string lnk) { object w = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell")); return w.GetType().InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, w, new object[] { lnk }); }
    public static string Cible(string lnk) { try { if (!File.Exists(lnk)) return ""; object s = Shell(lnk); return (string)s.GetType().InvokeMember("TargetPath", BindingFlags.GetProperty, null, s, null) ?? ""; } catch (Exception) { return ""; } }
    public static void Poser(string dossier, string arguments)
    {
        try
        {
            Directory.CreateDirectory(dossier); string lnk = Path.Combine(dossier, "VisioCaisse.lnk"); object s = Shell(lnk); Action<string, object> m = delegate(string n, object v) { s.GetType().InvokeMember(n, BindingFlags.SetProperty, null, s, new[] { v }); };
            m("TargetPath", Lieux.Exe); m("Arguments", arguments); m("WorkingDirectory", Lieux.Racine); m("IconLocation", Lieux.Exe + ",0"); m("Description", "VisioCaisse, contrôle des défauts de carrosserie"); s.GetType().InvokeMember("Save", BindingFlags.InvokeMethod, null, s, null);
        }
        catch (Exception) { }  // un raccourci absent n'empêche pas la station de marcher
    }
}

/// <summary>Quand ce programme se ferme, même tué, la station se ferme avec lui : jamais de station fantôme.</summary>
static class Lien
{
    [StructLayout(LayoutKind.Sequential)] struct Base { public long a, b; public uint drapeaux; public UIntPtr c, d; public uint e; public UIntPtr f; public uint g, h; }
    [StructLayout(LayoutKind.Sequential)] struct Etendu { public Base b; public ulong a1, a2, a3, a4, a5, a6; public UIntPtr m1, m2, m3, m4; }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern IntPtr CreateJobObject(IntPtr a, string n);
    [DllImport("kernel32.dll")] static extern bool SetInformationJobObject(IntPtr j, int c, ref Etendu i, int l);
    [DllImport("kernel32.dll")] static extern bool AssignProcessToJobObject(IntPtr j, IntPtr p);
    static readonly IntPtr lien = Creer();
    static IntPtr Creer() { IntPtr j = CreateJobObject(IntPtr.Zero, null); Etendu e = new Etendu(); e.b.drapeaux = 0x2000; SetInformationJobObject(j, 9, ref e, Marshal.SizeOf(e)); return j; }
    public static void Tenir(Process p) { try { AssignProcessToJobObject(lien, p.Handle); } catch (Exception) { } }
}

/// <summary>La station elle-même : la démarrer, la surveiller, l'arrêter.</summary>
class Station
{
    Process p; StreamWriter journal; readonly List<DateTime> chutes = new List<DateTime>(); public int Port; public bool Voulue; readonly object verrou = new object();
    public string Adresse { get { return "http://localhost:" + Port; } }
    public bool Vivante { get { lock (verrou) return p != null && !p.HasExited; } }

    static int PortEcrit() { try { Match m = Regex.Match(File.ReadAllText(File.Exists(Lieux.Config) ? Lieux.Config : Path.Combine(Lieux.Station, "config.json")), "\"port\"\\s*:\\s*(\\d+)"); int n; if (m.Success && int.TryParse(m.Groups[1].Value, out n) && n > 0 && n < 65536) return n; } catch (Exception) { } return 8080; }
    public static bool Prend(int port) { try { using (TcpClient c = new TcpClient()) { IAsyncResult r = c.BeginConnect(IPAddress.Loopback, port, null, null); return r.AsyncWaitHandle.WaitOne(700) && c.Connected; } } catch (Exception) { return false; } }
    /// <summary>Est-ce une station VisioCaisse qui répond sur ce port ?</summary>
    public static bool Repond(int port)
    {
        try { HttpWebRequest q = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:" + port + "/api/session"); q.Proxy = null; q.Timeout = q.ReadWriteTimeout = 3000; using (WebResponse r = q.GetResponse()) using (StreamReader l = new StreamReader(r.GetResponseStream())) { string t = l.ReadToEnd(); return t.Contains("\"premier\"") && t.Contains("\"nom\""); } }
        catch (Exception) { return false; }
    }

    /// <summary>Les processus Python d'une autre station, par leur ligne de commande et leur port. Rien d'autre n'est jamais fermé.</summary>
    public static List<int> Autres(int port)
    {
        List<int> l = new List<int>(); string t; Moteur.Executer(Path.Combine(Environment.SystemDirectory, "netstat.exe"), "-ano -p TCP", 15, out t); HashSet<int> qui = new HashSet<int>();
        foreach (Match m in Regex.Matches(t, @"127\.0\.0\.1:" + port + @"\s+0\.0\.0\.0:0\s+\S+\s+(\d+)")) qui.Add(int.Parse(m.Groups[1].Value));
        try
        {
            Dictionary<int, int> parent = new Dictionary<int, int>(); HashSet<int> python = new HashSet<int>();
            using (ManagementObjectSearcher s = new ManagementObjectSearcher("SELECT ProcessId, ParentProcessId, CommandLine FROM Win32_Process WHERE Name='python.exe'")) foreach (ManagementObject o in s.Get()) { int id = Convert.ToInt32(o["ProcessId"]); if ((o["CommandLine"] as string ?? "").Contains("main.py")) { python.Add(id); parent[id] = Convert.ToInt32(o["ParentProcessId"]); } }
            foreach (int id in qui) if (python.Contains(id)) { l.Add(id); if (python.Contains(parent[id])) l.Add(parent[id]); }
        }
        catch (Exception) { }
        return l;
    }

    public void ChoisirPort() { int n = PortEcrit(); while (Prend(n) && n < PortEcrit() + 30) n++; Port = n; }
    public static int PortHabituel { get { return PortEcrit(); } }

    public void Demarrer()
    {
        lock (verrou)
        {
            FileInfo j = new FileInfo(Lieux.Journal); if (j.Exists && j.Length > 3000000) { File.Delete(Lieux.Journal + ".ancien"); File.Move(Lieux.Journal, Lieux.Journal + ".ancien"); }
            if (journal == null) journal = new StreamWriter(new FileStream(Lieux.Journal, FileMode.Append, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete), new UTF8Encoding(false)) { AutoFlush = true };
            ProcessStartInfo i = new ProcessStartInfo(Moteur.Python, "-X utf8 -u main.py --sans-navigateur --lanceur") { WorkingDirectory = Lieux.Station, UseShellExecute = false, CreateNoWindow = true, RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true, StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8 };
            i.EnvironmentVariables["STATION_DOSSIER"] = Lieux.Donnees; i.EnvironmentVariables["PYTHONNOUSERSITE"] = "1"; i.EnvironmentVariables.Remove("PYTHONHOME"); i.EnvironmentVariables.Remove("PYTHONPATH"); i.EnvironmentVariables.Remove("STATION_PORT");
            if (Port != PortEcrit()) i.EnvironmentVariables["STATION_PORT"] = Port.ToString(); if (Moteur.NvidiaPret) { i.EnvironmentVariables["PYTHONPATH"] = Moteur.Nvidia; i.EnvironmentVariables["PATH"] = Moteur.CheminNvidia(Moteur.Nvidia) + i.EnvironmentVariables["PATH"]; }
            Ecrire("[" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "] démarrage, port " + Port); p = new Process { StartInfo = i };
            DataReceivedEventHandler lire = delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) Ecrire(e.Data); }; p.OutputDataReceived += lire; p.ErrorDataReceived += lire;
            p.Start(); Lien.Tenir(p); p.BeginOutputReadLine(); p.BeginErrorReadLine(); Voulue = true;
        }
    }
    /// <summary>Une ligne datée dans le journal : savoir plus tard qui a arrêté la station.</summary>
    public void Noter(string t) { if (journal != null) Ecrire("[" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "] " + t); }
    void Ecrire(string t) { try { lock (journal) journal.WriteLine(t); } catch (Exception) { } }

    /// <summary>Rend vrai s'il faut la relancer, faux si elle tombe trop souvent.</summary>
    public bool Relancer() { DateTime t = DateTime.Now; chutes.Add(t); chutes.RemoveAll(x => (t - x).TotalMinutes > 5); return chutes.Count <= 3; }
    public void Oublier() { chutes.Clear(); }

    public void Arreter()
    {
        Voulue = false; Process q; lock (verrou) q = p; if (q == null) return;
        try { if (!q.HasExited) { q.StandardInput.Close(); if (!q.WaitForExit(12000)) q.Kill(); q.WaitForExit(3000); } } catch (Exception) { }
    }
    public static string Fin() { try { return string.Join("\n", File.ReadAllLines(Lieux.Journal, Encoding.UTF8).Where(x => x.Trim() != "").Reverse().Take(4).Reverse().ToArray()); } catch (Exception) { return ""; } }
}

class Bouton : Button
{
    readonly bool plein;
    public Bouton(string t, bool plein) { Text = t; this.plein = plein; FlatStyle = FlatStyle.Flat; Font = new Font("Segoe UI Semibold", 10f); Cursor = Cursors.Hand; AutoSize = false; FlatAppearance.BorderSize = plein ? 0 : 1; Couleurs(); }
    protected override void OnEnabledChanged(EventArgs e) { base.OnEnabledChanged(e); Couleurs(); }
    void Couleurs() { BackColor = plein ? Enabled ? Color.FromArgb(36, 55, 130) : Color.FromArgb(168, 178, 210) : Color.White; ForeColor = plein ? Color.White : Color.FromArgb(19, 32, 47); FlatAppearance.BorderColor = Color.FromArgb(190, 200, 212); FlatAppearance.MouseOverBackColor = plein ? Color.FromArgb(48, 73, 164) : Color.FromArgb(241, 244, 248); }
}

class Fenetre : Form
{
    readonly Station station = new Station(); readonly NotifyIcon pres; readonly Image image; readonly ContextMenuStrip menu = new ContextMenuStrip(); readonly System.Windows.Forms.Timer veille = new System.Windows.Forms.Timer { Interval = 1000 };
    readonly Bouton ouvrir = new Bouton("Ouvrir la station", true), ecran = new Bouton("Grand écran", false), arreter = new Bouton("Arrêter", false), plus = new Bouton("Plus", false); readonly bool discret; string titre = "Démarrage", detail = ""; double part = -1; float k = 1; bool prete, quitter, dit, occupe; readonly EventWaitHandle appel;

    public Fenetre(bool discret, EventWaitHandle appel)
    {
        this.discret = discret; this.appel = appel; Text = "VisioCaisse"; Icon = Icon.ExtractAssociatedIcon(Lieux.Exe); FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen; BackColor = Color.White; DoubleBuffered = true; Font = new Font("Segoe UI", 10f);
        using (Graphics g = CreateGraphics()) k = g.DpiX / 96f; ClientSize = new Size(P(760), P(452));
        using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("voiture.jpg")) if (s != null) image = Image.FromStream(new MemoryStream(Lire(s)));
        Bouton[] l = { ouvrir, ecran, arreter, plus }; int[] larg = { 168, 126, 104, 84 }; int x = 24; for (int n = 0; n < 4; n++) { l[n].SetBounds(P(n == 3 ? 760 - 24 - larg[n] : x), P(388), P(larg[n]), P(40)); x += larg[n] + 10; l[n].Enabled = n == 3; Controls.Add(l[n]); }
        ouvrir.Click += delegate { Ouvrir(""); }; ecran.Click += delegate { Ouvrir("/ecran"); }; arreter.Click += delegate { if (station.Voulue) Arreter(); else Lancer(); }; plus.Click += delegate { Remplir(); menu.Show(plus, new Point(0, -menu.PreferredSize.Height - P(4))); };
        pres = new NotifyIcon { Icon = Icon, Text = "VisioCaisse", Visible = Lieux.Essai == "" }; pres.DoubleClick += delegate { Montrer(); }; pres.MouseUp += delegate(object s, MouseEventArgs e) { if (e.Button == MouseButtons.Right) { Remplir(); menu.Show(Cursor.Position); } };
        veille.Tick += delegate { Veiller(); };
        if (discret || Lieux.Essai != "") { WindowState = FormWindowState.Minimized; ShowInTaskbar = false; }
        Shown += delegate { if (discret || Lieux.Essai != "") Hide(); veille.Start(); Lancer(); };
        new Thread(delegate() { while (true) { appel.WaitOne(); try { BeginInvoke((Action)delegate { Montrer(); if (prete) Ouvrir(""); }); } catch (Exception) { } } }) { IsBackground = true }.Start();  // un deuxième double-clic : la même fenêtre revient
    }
    static byte[] Lire(Stream s) { using (MemoryStream m = new MemoryStream()) { s.CopyTo(m); return m.ToArray(); } }
    int P(double n) { return (int)Math.Round(n * k); }
    void Montrer() { ShowInTaskbar = true; Show(); WindowState = FormWindowState.Normal; Activate(); }

    void Dire(string t, string d, double p)
    {
        if (InvokeRequired) { try { BeginInvoke((Action)delegate { Dire(t, d, p); }); } catch (Exception) { } return; }
        titre = t; detail = d; part = p; pres.Text = ("VisioCaisse : " + t).Substring(0, Math.Min(63, 14 + t.Length)); Invalidate(new Rectangle(0, P(282), ClientSize.Width, P(100))); if (Lieux.Essai != "") Programme.Noter(t + (d != "" ? " | " + d : "") + (p >= 0 ? " " + (int)(100 * p) + " %" : ""));
    }
    DialogResult Demander(string t, string bouton, MessageBoxButtons b, MessageBoxIcon i) { if (Lieux.Essai != "") { Programme.Noter("QUESTION " + bouton + " : " + t.Replace("\n", " ")); return DialogResult.Yes; } return (DialogResult)Invoke((Func<DialogResult>)delegate { if (!Visible) Montrer(); return MessageBox.Show(this, t, "VisioCaisse", b, i); }); }
    void Faire(Action f) { occupe = true; new Thread(delegate() { try { f(); } catch (Arret e) { Dire("Arrêt", "", -1); Demander(e.Message, "arrêt", MessageBoxButtons.OK, MessageBoxIcon.Warning); Etat(); } catch (Exception e) { Dire("Arrêt", "", -1); Demander("Un problème est arrivé : " + e.Message, "arrêt", MessageBoxButtons.OK, MessageBoxIcon.Error); Etat(); } finally { occupe = false; } }) { IsBackground = true }.Start(); }
    void Etat() { if (InvokeRequired) { BeginInvoke((Action)Etat); return; } bool v = station.Voulue; prete = prete && v; ouvrir.Enabled = ecran.Enabled = prete; arreter.Enabled = prete || !v && !occupe || !v; arreter.Text = v ? "Arrêter" : "Démarrer"; }

    // ---------- le parcours ----------
    void Lancer()
    {
        Faire(delegate
        {
            Dire("Démarrage", "", -1); Moteur.Lire(); DateTime t = DateTime.Now;
            if (!Moteur.Pret) { Moteur.Installer(delegate(string e, double p) { if ((DateTime.Now - t).TotalMilliseconds > 90 || p > .88) { t = DateTime.Now; Dire("Première installation", e + ". Internet n'est pas nécessaire.", p); } }); }
            int port = Station.PortHabituel; if (Lieux.Essai != "" && port == 8080) throw new Arret("Un essai ne touche jamais la vraie station.");
            if (Station.Prend(port) && Station.Repond(port))
            {
                List<int> autres = Station.Autres(port);
                if (autres.Count > 0)
                {
                    if (Demander("Une autre station VisioCaisse tourne déjà sur cet ordinateur.\n\nLa fermer, puis ouvrir celle-ci ?", "fermer l'autre station", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) { Dire("L'autre station reste ouverte", "Rien n'a été changé.", -1); Etat(); return; }
                    foreach (int id in autres) try { Process.GetProcessById(id).Kill(); } catch (Exception) { }
                    for (int n = 0; n < 40 && Station.Prend(port); n++) Thread.Sleep(250);
                }
            }
            if (!File.Exists(Lieux.Config)) Donnees();
            DateTime vu = DateTime.Now; Moteur.RattraperNvidia(delegate(string e, double p) { if ((DateTime.Now - vu).TotalMilliseconds > 90) { vu = DateTime.Now; Dire("Carte NVIDIA", e, p); } });
            Ancienne.Retenir(); if (!File.Exists(Path.Combine(Lieux.Bureau, "VisioCaisse.lnk")) || Raccourci.Cible(Path.Combine(Lieux.Bureau, "VisioCaisse.lnk")) != Lieux.Exe) Raccourci.Poser(Lieux.Bureau, "");
            station.ChoisirPort(); Allumer(!discret);
        });
    }

    void Donnees()
    {
        string a = Ancienne.Chercher();
        if (a != "" && Demander("Une ancienne station est sur cet ordinateur :\n" + a + "\n\nReprendre ses comptes, ses réglages, ses photos et ses vidéos ? L'ancienne reste intacte.", "reprendre l'ancienne", MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes)
        {
            DateTime t = DateTime.Now; Action<string, double> dire = delegate(string e, double p) { if ((DateTime.Now - t).TotalMilliseconds > 90) { t = DateTime.Now; Dire("Reprise de l'ancienne station", e, p); } };
            Ancienne.Reprendre(a, dire); try { Moteur.ReprendreNvidia(a, dire); } catch (Exception) { }  // sans eux, la station marche sur le processeur
        }
        else File.Copy(Path.Combine(Lieux.Station, "config.json"), Lieux.Config, true);
    }

    void Allumer(bool navigateur)
    {
        prete = false; Dire("Démarrage de la station", "Chargement de l'intelligence artificielle", -1); station.Demarrer(); Etat(); DateTime fin = DateTime.Now.AddSeconds(150);
        while (!Station.Repond(station.Port)) { if (!station.Vivante) throw new Arret("La station ne démarre pas.\n\n" + Station.Fin() + "\n\nLe journal complet : " + Lieux.Journal); if (DateTime.Now > fin) throw new Arret("La station met trop de temps à démarrer. Redémarrer l'ordinateur, puis rouvrir VisioCaisse."); Thread.Sleep(300); }
        prete = true; Dire("La station est ouverte", station.Adresse + (Moteur.NvidiaPret ? ", avec la carte NVIDIA" : ""), 1); BeginInvoke((Action)delegate { Etat(); if (navigateur) Ouvrir(""); });
    }

    /// <summary>Pendant un essai automatique seulement : un ordre écrit dans un fichier remplace la souris.</summary>
    void Essayer()
    {
        string f = Path.Combine(Lieux.Essai, "ordre.txt"), o; try { if (!File.Exists(f)) return; o = File.ReadAllText(f).Trim(); File.Delete(f); } catch (IOException) { return; }
        Programme.Noter("ORDRE " + o); if (o == "arreter") Arreter(); else if (o == "demarrer") Lancer(); else if (o == "quitter") { quitter = true; Close(); }
        else if (o == "reparer") { prete = false; Faire(delegate { station.Arreter(); Moteur.Effacer(Moteur.Dossier); BeginInvoke((Action)Lancer); }); }
        else if (o.StartsWith("photo ")) using (Bitmap b = new Bitmap(ClientSize.Width, ClientSize.Height)) { using (Graphics g = Graphics.FromImage(b)) { g.Clear(Color.White); OnPaint(new PaintEventArgs(g, new Rectangle(0, 0, b.Width, b.Height))); } foreach (Control c in Controls) c.DrawToBitmap(b, c.Bounds); b.Save(Path.Combine(Lieux.Essai, o.Substring(6) + ".png")); }
    }

    void Veiller()
    {
        if (Lieux.Essai != "") Essayer();
        if (occupe || !station.Voulue || station.Vivante) return;
        station.Noter("la station est tombée toute seule"); prete = false; Etat(); if (!station.Relancer()) { station.Voulue = false; station.Oublier(); Dire("La station s'est arrêtée plusieurs fois", "Cliquer sur Démarrer, ou voir le journal dans « Plus »", -1); Etat(); return; }
        Faire(delegate { station.ChoisirPort(); Allumer(false); });  // elle est tombée : la relancer seule
    }

    void Arreter()
    {
        if (Lieux.Essai == "" && MessageBox.Show(this, "Arrêter la station ? La recherche des défauts et l'enregistrement s'arrêtent.", "VisioCaisse", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
        station.Noter("arrêt : bouton Arrêter"); prete = false; station.Voulue = false; ouvrir.Enabled = ecran.Enabled = arreter.Enabled = false; Faire(delegate { Dire("Arrêt de la station", "Fin des vidéos en cours", -1); station.Arreter(); Dire("La station est arrêtée", "", 0); occupe = false; Etat(); });
    }

    void Ouvrir(string page)
    {
        string u = station.Adresse + page; if (Lieux.Essai != "") { Programme.Noter("NAVIGATEUR " + u); return; }
        foreach (string b in new[] { "ProgramFiles(x86)", "ProgramFiles" }) { string e = Path.Combine(Environment.GetEnvironmentVariable(b) ?? "", "Microsoft\\Edge\\Application\\msedge.exe"); if (File.Exists(e)) try { Process.Start(e, "--app=" + u + (page == "" ? " --start-maximized" : " --start-fullscreen")); return; } catch (Exception) { } }
        try { Process.Start(u); } catch (Exception) { MessageBox.Show(this, "Ouvrir cette adresse dans un navigateur : " + u, "VisioCaisse"); }
    }

    // ---------- le menu ----------
    void Remplir()
    {
        menu.Items.Clear(); Action<string, bool, bool, Action> a = delegate(string t, bool oui, bool coche, Action f) { ToolStripMenuItem i = new ToolStripMenuItem(t) { Enabled = oui, Checked = coche }; i.Click += delegate { f(); }; menu.Items.Add(i); };
        a("Ouvrir la station", prete, false, delegate { Ouvrir(""); }); a("Grand écran", prete, false, delegate { Ouvrir("/ecran"); }); menu.Items.Add(new ToolStripSeparator());
        string lnk = Path.Combine(Lieux.Demarrage, "VisioCaisse.lnk"); bool auto = File.Exists(lnk);
        a("Autoriser le réseau (pare-feu)", Moteur.Id != null && Moteur.Pret, false, Reseau); a("Démarrer avec Windows", true, auto, delegate { if (auto) File.Delete(lnk); else Raccourci.Poser(Lieux.Demarrage, "--discret"); });
        if (Moteur.CarteNvidia && Moteur.Id != null) a(Moteur.NvidiaPret ? "Carte NVIDIA utilisée" : "Accélérer avec la carte NVIDIA (2,2 Go)", !Moteur.NvidiaPret && Moteur.Pret && !occupe, Moteur.NvidiaPret, Nvidia);
        a("Réparer l'installation", !occupe, false, Reparer); menu.Items.Add(new ToolStripSeparator());
        a("Dossier des données", true, false, delegate { Process.Start("explorer.exe", "\"" + Lieux.Donnees + "\""); }); a("Journal", File.Exists(Lieux.Journal), false, delegate { Process.Start("notepad.exe", "\"" + Lieux.Journal + "\""); }); menu.Items.Add(new ToolStripSeparator());
        a("Arrêter et quitter", true, false, delegate { if (!station.Vivante || MessageBox.Show("Arrêter la station et quitter ?", "VisioCaisse", MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes) { quitter = true; Close(); } });
    }

    void Reseau()
    {
        if (MessageBox.Show(this, "Le pare-feu de Windows va laisser passer la station sur le réseau proche : caméras industrielles, caméras réseau, téléphones et autres écrans.\n\nWindows va demander l'autorisation. Continuer ?", "VisioCaisse", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
        Faire(delegate { try { using (Process q = Process.Start(new ProcessStartInfo(Lieux.Exe, "--pare-feu \"" + Moteur.Python + "\"") { Verb = "runas", UseShellExecute = true })) { q.WaitForExit(30000); Demander(q.ExitCode == 0 ? "C'est fait : le pare-feu laisse passer la station." : "Le pare-feu a refusé. Demander au service informatique.", "pare-feu", MessageBoxButtons.OK, MessageBoxIcon.Information); } } catch (System.ComponentModel.Win32Exception) { } });
    }

    void Nvidia()
    {
        if (MessageBox.Show(this, "Télécharger les outils de la carte NVIDIA (2,2 Go) ? La recherche des défauts sera plus rapide. Internet est nécessaire, une seule fois.", "VisioCaisse", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
        Faire(delegate { bool bon = Moteur.TelechargerNvidia(delegate(string e, double p) { Dire("Carte NVIDIA", e, p); }); if (bon) { station.Arreter(); Allumer(false); } else { Demander("Les outils NVIDIA ne se sont pas installés : vérifier internet, puis recommencer. La station marche sans eux.", "nvidia", MessageBoxButtons.OK, MessageBoxIcon.Information); Dire(prete ? "La station est ouverte" : "Prêt", station.Adresse, 1); Etat(); } });
    }

    void Reparer()
    {
        if (MessageBox.Show(this, "Arrêter la station et réinstaller ses composants ? Les comptes, les réglages et l'historique ne changent pas.", "VisioCaisse", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
        prete = false; Faire(delegate { station.Arreter(); Moteur.Effacer(Moteur.Dossier); Moteur.Effacer(Moteur.Nvidia); BeginInvoke((Action)Lancer); });
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (!quitter && e.CloseReason == CloseReason.UserClosing && station.Vivante) { e.Cancel = true; Hide(); if (!dit) { dit = true; pres.ShowBalloonTip(5000, "VisioCaisse continue", "La station tourne toujours. Pour l'arrêter : clic droit ici, « Arrêter et quitter ».", ToolTipIcon.Info); } return; }
        station.Noter("fermeture : " + (quitter ? "Arrêter et quitter" : e.CloseReason == CloseReason.WindowsShutDown ? "Windows s'arrête" : e.CloseReason.ToString())); veille.Stop(); pres.Visible = false; station.Arreter(); base.OnFormClosing(e);
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        Graphics g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias; g.InterpolationMode = InterpolationMode.HighQualityBicubic; g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit; int l = ClientSize.Width, h = P(270);
        using (SolidBrush b = new SolidBrush(Color.FromArgb(4, 6, 12))) g.FillRectangle(b, 0, 0, l, h);
        if (image != null) { float q = Math.Max((float)l / image.Width, (float)h / image.Height); g.SetClip(new Rectangle(0, 0, l, h)); g.DrawImage(image, (l - image.Width * q) / 2, (h - image.Height * q) / 2, image.Width * q, image.Height * q); using (LinearGradientBrush b = new LinearGradientBrush(new Rectangle(0, 0, l, h), Color.FromArgb(150, 4, 6, 12), Color.FromArgb(0, 4, 6, 12), 0f)) g.FillRectangle(b, 0, 0, l, h); g.ResetClip(); }
        using (Font f = new Font("Segoe UI Semibold", 25f)) using (Font d = new Font("Segoe UI", 11f)) { g.DrawString("VisioCaisse", f, Brushes.White, P(20), P(20)); using (SolidBrush b = new SolidBrush(Color.FromArgb(214, 222, 236))) g.DrawString("Contrôle des défauts de carrosserie", d, b, P(24), P(66)); }
        using (Font f = new Font("Segoe UI Semibold", 12.5f)) using (SolidBrush b = new SolidBrush(Color.FromArgb(19, 32, 47))) g.DrawString(titre, f, b, P(21), P(286)); using (SolidBrush b = new SolidBrush(Color.FromArgb(79, 96, 119))) g.DrawString(detail, Font, b, new RectangleF(P(22), P(313), l - P(44), P(24)), new StringFormat { Trimming = StringTrimming.EllipsisCharacter, FormatFlags = StringFormatFlags.NoWrap });
        Rectangle r = new Rectangle(P(24), P(348), l - P(48), P(8)); using (SolidBrush b = new SolidBrush(Color.FromArgb(227, 233, 240))) g.FillRectangle(b, r);
        if (part > 0) using (SolidBrush b = new SolidBrush(prete ? Color.FromArgb(23, 131, 79) : Color.FromArgb(36, 55, 130))) g.FillRectangle(b, r.X, r.Y, (int)(r.Width * Math.Min(1, part)), r.Height);
        using (Font f = new Font("Segoe UI", 8.5f)) using (SolidBrush b = new SolidBrush(Color.FromArgb(120, 134, 152))) { string s = "par Reda OUZIDANE"; g.DrawString(s, f, b, l - P(24) - g.MeasureString(s, f).Width, P(361)); }
    }
}

static class Programme
{
    public static void Noter(string t) { try { lock (typeof(Programme)) File.AppendAllText(Path.Combine(Lieux.Essai, "essai.log"), DateTime.Now.ToString("HH:mm:ss.f") + " " + t + "\r\n"); } catch (Exception) { } }

    /// <summary>Lancé une seule fois avec les droits d'administrateur : une règle, pour ce programme seulement, et pour le réseau proche seulement.</summary>
    static int PareFeu(string python)
    {
        if (!Regex.IsMatch(python, @"^[A-Za-z]:\\[^""<>|]*\\VisioCaisse\\moteur-[0-9a-f]{10}\\python\.exe$") || !File.Exists(python)) return 2;
        string n = Path.Combine(Environment.SystemDirectory, "netsh.exe"), r; Moteur.Executer(n, "advfirewall firewall delete rule name=\"VisioCaisse\"", 20, out r);
        return Moteur.Executer(n, "advfirewall firewall add rule name=\"VisioCaisse\" dir=in action=allow enable=yes profile=any remoteip=localsubnet program=\"" + python + "\"", 20, out r);
    }

    [STAThread]
    static int Main(string[] a)
    {
        if (a.Length == 2 && a[0] == "--pare-feu") return PareFeu(a[1]);
        Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false); string cle; using (SHA256 h = SHA256.Create()) cle = "VisioCaisse-" + BitConverter.ToString(h.ComputeHash(Encoding.UTF8.GetBytes(Lieux.Racine.ToLowerInvariant()))).Replace("-", "").Substring(0, 16);
        bool premier; using (Mutex m = new Mutex(true, "Local\\" + cle, out premier)) using (EventWaitHandle e = new EventWaitHandle(false, EventResetMode.AutoReset, "Local\\" + cle + "-appel"))
        {
            if (!premier) { e.Set(); return 0; }
            try { Application.Run(new Fenetre(a.Contains("--discret"), e)); } catch (Exception x) { MessageBox.Show("VisioCaisse ne s'ouvre pas : " + x.Message, "VisioCaisse", MessageBoxButtons.OK, MessageBoxIcon.Error); return 1; }
            GC.KeepAlive(m);
        }
        return 0;
    }
}
