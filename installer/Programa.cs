// AAE Corporation.exe: abre o programa instalado, mostra o ícone ao lado do relógio e encerra tudo ao sair.
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

static class Programa
{
    const string Nome = "AAE Corporation";
    static readonly string Raiz = AppDomain.CurrentDomain.BaseDirectory;
    static Process motor;
    static string endereco, chave;
    static NotifyIcon icone;
    static Form espera;
    static bool saindo;

    static string Dados
    {
        get
        {
            string d = Environment.GetEnvironmentVariable("AAE_HOME");
            return string.IsNullOrEmpty(d) ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), Nome) : d;
        }
    }

    [STAThread]
    static void Main(string[] args)
    {
        bool primeiro;
        using (var unico = new Mutex(true, @"Local\AAE-Corporation", out primeiro))
        using (var abrir = new EventWaitHandle(false, EventResetMode.AutoReset, @"Local\AAE-Corporation-Abrir"))
        using (var sair = new EventWaitHandle(false, EventResetMode.AutoReset, @"Local\AAE-Corporation-Sair"))
        {
            if (Array.IndexOf(args, "/sair") >= 0) { if (!primeiro) sair.Set(); return; }
            if (!primeiro) { abrir.Set(); return; }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            espera = Espera();
            espera.Show();
            var alca = espera.Handle;
            string volta = Array.Find(args, a => a.StartsWith("/restaurar="));
            if (volta != null) Restaurar(volta.Substring(11)); else Iniciar();
            ThreadPool.RegisterWaitForSingleObject(abrir, delegate { Tela(Abrir); }, null, -1, false);
            ThreadPool.RegisterWaitForSingleObject(sair, delegate { Tela(Sair); }, null, -1, true);
            SystemEvents.SessionEnding += delegate { Encerrar(8000); };
            Application.Run();
            Encerrar(30000);
        }
    }

    static void Tela(Action a) { try { espera.BeginInvoke(a); } catch (InvalidOperationException) { } }

    static Form Espera()
    {
        var f = new Form { Text = Nome, ClientSize = new Size(420, 150), FormBorderStyle = FormBorderStyle.FixedDialog, MaximizeBox = false, StartPosition = FormStartPosition.CenterScreen, BackColor = Color.White,
                           Font = new Font("Segoe UI", 10f), Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath), AutoScaleMode = AutoScaleMode.Dpi };
        f.Controls.Add(new Label { Text = "Abrindo o AAE Corporation", Font = new Font("Segoe UI Semibold", 14f), AutoSize = true, Location = new Point(24, 22) });
        f.Controls.Add(new Label { Text = "Na primeira vez pode levar até um minuto.", ForeColor = Color.DimGray, AutoSize = true, Location = new Point(26, 58) });
        f.Controls.Add(new ProgressBar { Style = ProgressBarStyle.Marquee, Location = new Point(28, 98), Size = new Size(364, 10) });
        f.FormClosing += delegate(object s, FormClosingEventArgs e) { if (!saindo && e.CloseReason == CloseReason.UserClosing) { e.Cancel = true; Sair(); } };
        return f;
    }

    static void Iniciar()
    {
        var b = new byte[32];
        using (var r = RandomNumberGenerator.Create()) r.GetBytes(b);
        chave = BitConverter.ToString(b).Replace("-", "").ToLowerInvariant();
        var p = new ProcessStartInfo(Path.Combine(Raiz, @"python\python.exe"), "-I -X utf8 -m aae.cli desktop")
        { UseShellExecute = false, CreateNoWindow = true, RedirectStandardInput = true, RedirectStandardOutput = true, StandardOutputEncoding = Encoding.UTF8, WorkingDirectory = Raiz };
        try { motor = Process.Start(p); }
        catch (Exception e) { Falha("O programa não abriu: " + e.Message + "\n\nInstale novamente."); return; }
        string erro = null;
        motor.OutputDataReceived += delegate(object s, DataReceivedEventArgs e)
        {
            if (e.Data == null) return;
            if (e.Data.StartsWith("PRONTO ")) { endereco = e.Data.Substring(7).Trim(); Tela(Pronto); }
            else if (e.Data.StartsWith("ERRO ")) erro = e.Data.Substring(5);
        };
        var este = motor;
        motor.EnableRaisingEvents = true;
        motor.Exited += delegate
        {
            este.WaitForExit();
            if (!saindo && este == motor) Tela(delegate { Falha((erro ?? "O programa parou de funcionar.") + "\n\nRegistros: " + Path.Combine(Dados, "registros")); });
        };
        motor.BeginOutputReadLine();
        var linha = Encoding.ASCII.GetBytes(chave + "\n");  // direto em bytes: o escritor do .NET pode pôr uma marca invisível antes da chave
        motor.StandardInput.BaseStream.Write(linha, 0, linha.Length);
        motor.StandardInput.BaseStream.Flush();
    }

    static void Pronto()
    {
        if (saindo) return;
        espera.Hide();
        if (icone != null) { Abrir(); return; }
        var menu = new ContextMenuStrip();
        menu.Items.Add("Abrir", null, delegate { Abrir(); });
        menu.Items.Add("Pasta dos meus dados", null, delegate { Process.Start("explorer.exe", "\"" + Dados + "\""); });
        menu.Items.Add("Restaurar backup", null, delegate { EscolherBackup(); });
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("Sair", null, delegate { Sair(); });
        icone = new NotifyIcon { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath), Text = Nome, ContextMenuStrip = menu, Visible = true };
        icone.DoubleClick += delegate { Abrir(); };
        Abrir();
        icone.ShowBalloonTip(6000, Nome, "Os agentes continuam trabalhando enquanto este ícone estiver aqui. Para encerrar, clique com o botão direito e escolha Sair.", ToolTipIcon.None);
    }

    // Janela própria, sem barra de endereço, pelo Edge ou pelo Chrome. Sem nenhum dos dois, abre uma aba no navegador padrão. A chave vai depois do #, que não é enviado pela rede.
    static void Abrir()
    {
        if (endereco == null) { espera.Activate(); return; }
        string url = endereco + "/login#k=" + chave;
        if (Environment.GetEnvironmentVariable("AAE_SEM_JANELA") == "1") { File.WriteAllText(Path.Combine(Dados, "abrir.txt"), url); return; }
        foreach (var nome in new[] { "msedge.exe", "chrome.exe" })
            foreach (var hive in new[] { Registry.CurrentUser, Registry.LocalMachine })
                using (var k = hive.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\" + nome))
                {
                    var exe = k == null ? null : k.GetValue(null) as string;
                    if (exe != null && File.Exists(exe.Trim('"'))) { Process.Start(new ProcessStartInfo(exe.Trim('"'), "--app=\"" + url + "\" --window-size=1440,900") { UseShellExecute = false }); return; }
                }
        Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
    }

    static void EscolherBackup()
    {
        if (endereco == null) return;
        using (var d = new OpenFileDialog { Title = "Escolha o backup", Filter = "Backup do AAE Corporation|aae-*.zip", InitialDirectory = Path.Combine(Dados, "backups") })
        {
            if (d.ShowDialog() != DialogResult.OK) return;
            if (MessageBox.Show("Voltar o estúdio ao backup " + Path.GetFileName(d.FileName) + "?\n\nO programa fecha e abre de novo. Os dados de agora não são apagados: ficam guardados numa pasta \"anterior\", ao lado.", Nome, MessageBoxButtons.OKCancel, MessageBoxIcon.Question) != DialogResult.OK) return;
            Restaurar(d.FileName);
        }
    }

    // Para o programa, troca os dados e abre de novo. Fora da tela principal, para a janela de espera continuar viva
    static void Restaurar(string arquivo)
    {
        endereco = null;
        espera.Show();
        var antes = motor;
        motor = null;
        ThreadPool.QueueUserWorkItem(delegate
        {
            string saida = "";
            try
            {
                if (antes != null) { antes.StandardInput.Close(); if (!antes.WaitForExit(30000)) antes.Kill(); }
                var p = new ProcessStartInfo(Path.Combine(Raiz, @"python\python.exe"), "-I -X utf8 -m aae.cli desktop-restore \"" + arquivo + "\"")
                { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, StandardOutputEncoding = Encoding.UTF8, WorkingDirectory = Raiz };
                using (var r = Process.Start(p)) { saida = r.StandardOutput.ReadToEnd(); r.WaitForExit(); }
            }
            catch (Exception e) { saida = "ERRO " + e.Message; }
            Tela(delegate
            {
                if (!saida.Contains("PRONTO ")) MessageBox.Show(saida.Contains("ERRO ") ? saida.Substring(saida.IndexOf("ERRO ") + 5) : "O backup não pôde ser restaurado.", Nome, MessageBoxButtons.OK, MessageBoxIcon.Error);
                Iniciar();
            });
        });
    }

    static void Falha(string m) { saindo = true; if (Environment.GetEnvironmentVariable("AAE_SEM_JANELA") == "1") File.WriteAllText(Path.Combine(Dados, "abrir.txt"), "ERRO " + m); else MessageBox.Show(m, Nome, MessageBoxButtons.OK, MessageBoxIcon.Error); Application.Exit(); }

    static void Sair() { saindo = true; if (icone != null) icone.Visible = false; Application.Exit(); }

    static void Encerrar(int ms)
    {
        saindo = true;
        if (motor == null) return;
        try
        {
            motor.StandardInput.Close();
            if (!motor.WaitForExit(ms)) motor.Kill();
        }
        catch (Exception) { }
    }
}
