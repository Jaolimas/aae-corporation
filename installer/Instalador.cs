// Instalador e desinstalador. Instala só para a pessoa atual, sem pedir administrador. Sem o pacote embutido, vira desinstalador.
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Win32;

static class Instalador
{
    const string Nome = "AAE Corporation", Marca = "aae-instalado.txt", Registro = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\AAECorporation";
    static string raiz = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", Nome);
    static bool silencioso, atalhos = true;
    static string Dados { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), Nome); } }
    static string[] Atalhos { get { return new[] { Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), Nome + ".lnk"), Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), Nome + ".lnk") }; } }

    [STAThread]
    static int Main(string[] args)
    {
        foreach (var a in args)
        {
            if (a == "/silencioso") silencioso = true;
            else if (a == "/sem-atalhos") atalhos = false;
            else if (a.StartsWith("/pasta=")) raiz = Path.GetFullPath(a.Substring(7)).TrimEnd('\\');
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        try { return Pacote() == null ? Desinstalar(args) : silencioso ? Direto() : Janela(); }
        catch (Exception e)
        {
            if (silencioso) { Console.Error.WriteLine(e.Message); return 1; }
            MessageBox.Show(e.Message, Nome, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    static Stream Pacote() { return Assembly.GetExecutingAssembly().GetManifestResourceStream("pacote.zip"); }
    static string Versao { get { var v = Assembly.GetExecutingAssembly().GetName().Version; return v.Major + "." + v.Minor + "." + v.Build; } }
    static int Direto() { Instalar(delegate { }); return 0; }

    // --- Instalação ---------------------------------------------------------
    static void Instalar(Action<int> progresso)
    {
        if (!Environment.Is64BitOperatingSystem) throw new Exception("Este programa precisa do Windows de 64 bits.");
        bool existe = Directory.Exists(raiz) && Directory.GetFileSystemEntries(raiz).Length > 0;
        if (existe && !File.Exists(Path.Combine(raiz, Marca))) throw new Exception("A pasta " + raiz + " já existe e não é do AAE Corporation. Nada foi alterado.");
        string nova = raiz + ".novo", antiga = raiz + ".antigo";
        Apagar(nova); Apagar(antiga);
        Directory.CreateDirectory(nova);
        File.WriteAllText(Path.Combine(nova, Marca), Versao);
        try
        {
            using (var zip = new ZipArchive(Pacote(), ZipArchiveMode.Read))
            {
                int n = 0;
                string dentro = Path.GetFullPath(nova) + "\\";
                foreach (var e in zip.Entries)
                {
                    string alvo = Path.GetFullPath(Path.Combine(nova, e.FullName));
                    if (!alvo.StartsWith(dentro, StringComparison.OrdinalIgnoreCase)) throw new Exception("Pacote inválido.");
                    if (e.Name != "") { Directory.CreateDirectory(Path.GetDirectoryName(alvo)); e.ExtractToFile(alvo); }
                    if (++n % 50 == 0) progresso(n * 100 / zip.Entries.Count);
                }
            }
            if (existe) { Fechar(); Tentar(delegate { Directory.Move(raiz, antiga); }); }
            else if (Directory.Exists(raiz)) Directory.Delete(raiz);
            try { Tentar(delegate { Directory.Move(nova, raiz); }); }
            catch { if (existe) Directory.Move(antiga, raiz); throw; }
        }
        catch { Apagar(nova); throw; }
        try { Apagar(antiga); } catch (IOException) { } catch (UnauthorizedAccessException) { }
        if (atalhos) Registrar();
        progresso(100);
    }

    static void Registrar()
    {
        string exe = Path.Combine(raiz, Nome + ".exe");
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        foreach (var a in Atalhos)
        {
            var l = shell.CreateShortcut(a);
            l.TargetPath = exe; l.WorkingDirectory = raiz; l.IconLocation = exe + ",0"; l.Description = "Estúdio de projetos com agentes de IA";
            l.Save();
        }
        using (var k = Registry.CurrentUser.CreateSubKey(Registro))
        {
            k.SetValue("DisplayName", Nome); k.SetValue("DisplayVersion", Versao); k.SetValue("Publisher", Nome); k.SetValue("DisplayIcon", exe);
            k.SetValue("InstallLocation", raiz); k.SetValue("UninstallString", "\"" + Path.Combine(raiz, "Desinstalar.exe") + "\"");
            k.SetValue("NoModify", 1); k.SetValue("NoRepair", 1);
        }
    }

    // Pede para o programa aberto encerrar e espera: o banco precisa fechar em ordem
    static void Fechar()
    {
        EventWaitHandle sair;
        if (!EventWaitHandle.TryOpenExisting(@"Local\AAE-Corporation-Sair", out sair)) return;
        using (sair) sair.Set();
        for (int i = 0; i < 80; i++)
        {
            Mutex m;
            if (!Mutex.TryOpenExisting(@"Local\AAE-Corporation", out m)) return;
            m.Dispose();
            Thread.Sleep(500);
        }
        throw new Exception("Feche o AAE Corporation (ícone ao lado do relógio, Sair) e tente de novo.");
    }

    static void Tentar(Action a)
    {
        for (int i = 0; ; i++)
            try { a(); return; }
            catch (IOException) { if (i > 20) throw; Thread.Sleep(500); }
            catch (UnauthorizedAccessException) { if (i > 20) throw; Thread.Sleep(500); }
    }

    // Só apaga pasta que tem a marca deste instalador
    static void Apagar(string pasta)
    {
        if (!Directory.Exists(pasta)) return;
        if (!File.Exists(Path.Combine(pasta, Marca))) throw new Exception("A pasta " + pasta + " não é do AAE Corporation. Nada foi apagado.");
        Tentar(delegate
        {
            foreach (var d in Directory.GetDirectories(pasta)) Directory.Delete(d, true);
            foreach (var f in Directory.GetFiles(pasta)) if (Path.GetFileName(f) != Marca) File.Delete(f);
            Directory.Delete(pasta, true);
        });
    }

    // --- Desinstalação ------------------------------------------------------
    static int Desinstalar(string[] args)
    {
        string aqui = Path.GetDirectoryName(Application.ExecutablePath);
        if (Array.IndexOf(args, "/agora") < 0)
        {
            if (!File.Exists(Path.Combine(aqui, Marca))) throw new Exception("Abra o desinstalador na pasta do programa.");
            if (!silencioso && MessageBox.Show("Remover o AAE Corporation deste computador?\n\nSeus projetos e backups continuam em:\n" + Dados, Nome, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return 0;
            string copia = Path.Combine(Path.GetTempPath(), "aae-desinstalar-" + Guid.NewGuid().ToString("N") + ".exe");
            File.Copy(Application.ExecutablePath, copia);
            Process.Start(new ProcessStartInfo(copia, "/agora \"/pasta=" + aqui + "\"" + (silencioso ? " /silencioso" : "") + (atalhos ? "" : " /sem-atalhos")) { UseShellExecute = false, WorkingDirectory = Path.GetTempPath() });
            return 0;
        }
        Fechar();
        Apagar(raiz);
        if (atalhos)
        {
            foreach (var a in Atalhos) if (File.Exists(a)) File.Delete(a);
            Registry.CurrentUser.DeleteSubKeyTree(Registro, false);
        }
        if (!silencioso) MessageBox.Show("Programa removido.\n\nSeus projetos e backups continuam em:\n" + Dados, Nome, MessageBoxButtons.OK, MessageBoxIcon.Information);
        return 0;
    }

    // --- Janela -------------------------------------------------------------
    static int Janela()
    {
        var f = new Form { Text = "Instalar " + Nome, ClientSize = new Size(520, 300), FormBorderStyle = FormBorderStyle.FixedDialog, MaximizeBox = false, StartPosition = FormStartPosition.CenterScreen, BackColor = Color.White,
                           Font = new Font("Segoe UI", 10f), Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath), AutoScaleMode = AutoScaleMode.Dpi };
        var titulo = new Label { Text = Nome, Font = new Font("Segoe UI Semibold", 20f), AutoSize = true, Location = new Point(28, 26) };
        var texto = new Label { Text = "Versão " + Versao + ". Ocupa cerca de 700 MB e não pede administrador.\n\nOs agentes usam o Claude Code deste computador, com a sua conta. Se ele ainda não estiver instalado, o programa mostra como instalar.",
                                Location = new Point(31, 80), Size = new Size(458, 110) };
        var barra = new ProgressBar { Location = new Point(32, 200), Size = new Size(456, 10), Visible = false };
        var ok = new Button { Text = "Instalar", Location = new Point(368, 240), Size = new Size(120, 36), FlatStyle = FlatStyle.Flat, BackColor = Color.FromArgb(0, 113, 227), ForeColor = Color.White };
        ok.FlatAppearance.BorderSize = 0;
        f.AcceptButton = ok;
        f.Controls.AddRange(new Control[] { titulo, texto, barra, ok });
        bool pronto = false, ocupado = false;
        f.FormClosing += delegate(object s, FormClosingEventArgs e) { if (ocupado) e.Cancel = true; };
        ok.Click += delegate
        {
            if (pronto) { Process.Start(new ProcessStartInfo(Path.Combine(raiz, Nome + ".exe")) { WorkingDirectory = raiz, UseShellExecute = false }); f.Close(); return; }
            ocupado = true; ok.Enabled = false; barra.Visible = true; texto.Text = "Instalando. Leva cerca de um minuto.";
            Task.Factory.StartNew(delegate { Instalar(delegate(int n) { f.BeginInvoke((Action)delegate { barra.Value = Math.Min(100, n); }); }); }).ContinueWith(delegate(Task t)
            {
                ocupado = false; ok.Enabled = true;
                if (t.Exception != null) { barra.Visible = false; texto.Text = "Não foi possível instalar.\n\n" + t.Exception.InnerException.Message; ok.Text = "Tentar de novo"; return; }
                pronto = true; texto.Text = "Instalação concluída. O ícone está na área de trabalho e no menu Iniciar."; ok.Text = "Abrir";
            }, TaskScheduler.FromCurrentSynchronizationContext());
        };
        Application.Run(f);
        return 0;
    }
}
