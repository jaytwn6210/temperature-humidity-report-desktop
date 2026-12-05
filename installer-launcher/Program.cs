using System.Diagnostics;
using System.Reflection;
using System.Windows.Forms;

internal static class Program
{
    private const string AppId = "tw.jaytwn6210.temperaturehumidityreport";
    private const string PayloadName = "VelopackSetup.exe";

    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--verify-payload")
        {
            using Stream? resource = Assembly.GetExecutingAssembly().GetManifestResourceStream(PayloadName);
            return resource is not null && resource.Length > 1_000_000 && resource.ReadByte() == 'M' && resource.ReadByte() == 'Z' ? 0 : 1;
        }

        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        using var dialog = new InstallLocationDialog();
        if (dialog.ShowDialog() != DialogResult.OK)
            return 0;

        string temporaryDirectory = Path.Combine(Path.GetTempPath(), AppId + "-setup-" + Guid.NewGuid().ToString("N"));
        try
        {
            Directory.CreateDirectory(temporaryDirectory);
            string setupPath = Path.Combine(temporaryDirectory, PayloadName);
            using (Stream resource = Assembly.GetExecutingAssembly().GetManifestResourceStream(PayloadName)
                   ?? throw new InvalidOperationException("找不到安裝程式內容。"))
            using (FileStream output = File.Create(setupPath))
                resource.CopyTo(output);

            var startInfo = new ProcessStartInfo(setupPath) { UseShellExecute = false };
            startInfo.ArgumentList.Add("--installto");
            startInfo.ArgumentList.Add(dialog.InstallPath);
            using Process process = Process.Start(startInfo) ?? throw new InvalidOperationException("無法啟動安裝程式。");
            process.WaitForExit();
            if (process.ExitCode != 0)
            {
                MessageBox.Show("安裝未完成。請確認所選資料夾可寫入後重試。", "溫濕度分析報表", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return process.ExitCode;
            }
            return 0;
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message, "溫濕度分析報表安裝失敗", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
        finally
        {
            try { Directory.Delete(temporaryDirectory, recursive: true); }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }
    }
}

internal sealed class InstallLocationDialog : Form
{
    private readonly TextBox pathBox;
    public string InstallPath { get; private set; } = string.Empty;

    public InstallLocationDialog()
    {
        Text = "溫濕度分析報表 — 選擇安裝位置";
        ClientSize = new System.Drawing.Size(550, 170);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        MinimizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        AutoScaleMode = AutoScaleMode.Dpi;

        var instruction = new Label { Text = "請選擇程式的安裝資料夾：", AutoSize = true, Location = new System.Drawing.Point(20, 20) };
        pathBox = new TextBox
        {
            Text = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "tw.jaytwn6210.temperaturehumidityreport"),
            Location = new System.Drawing.Point(20, 52),
            Size = new System.Drawing.Size(410, 26)
        };
        var browseButton = new Button { Text = "瀏覽…", Location = new System.Drawing.Point(440, 50), Size = new System.Drawing.Size(90, 30) };
        browseButton.Click += (_, _) => Browse();
        var installButton = new Button { Text = "安裝", Location = new System.Drawing.Point(345, 110), Size = new System.Drawing.Size(88, 34) };
        installButton.Click += (_, _) => BeginInstall();
        var cancelButton = new Button { Text = "取消", Location = new System.Drawing.Point(442, 110), Size = new System.Drawing.Size(88, 34), DialogResult = DialogResult.Cancel };
        AcceptButton = installButton;
        CancelButton = cancelButton;
        Controls.AddRange([instruction, pathBox, browseButton, installButton, cancelButton]);
    }

    private void Browse()
    {
        using var picker = new FolderBrowserDialog { Description = "選擇溫濕度分析報表的安裝資料夾", ShowNewFolderButton = true };
        string current = pathBox.Text.Trim();
        if (Directory.Exists(current))
            picker.SelectedPath = current;
        else
        {
            try
            {
                string? parent = Path.GetDirectoryName(current);
                if (Directory.Exists(parent))
                    picker.SelectedPath = parent!;
            }
            catch (ArgumentException) { }
        }
        if (picker.ShowDialog(this) == DialogResult.OK)
            pathBox.Text = picker.SelectedPath;
    }

    private void BeginInstall()
    {
        string input = pathBox.Text.Trim().Trim('"');
        if (input.Length == 0 || !Path.IsPathFullyQualified(input))
        {
            MessageBox.Show(this, "請輸入完整的安裝路徑。", Text, MessageBoxButtons.OK, MessageBoxIcon.Warning);
            pathBox.Focus();
            return;
        }
        try
        {
            InstallPath = Path.GetFullPath(input);
            DialogResult = DialogResult.OK;
        }
        catch (Exception error) when (error is ArgumentException or NotSupportedException or PathTooLongException)
        {
            MessageBox.Show(this, "安裝路徑無效。", Text, MessageBoxButtons.OK, MessageBoxIcon.Warning);
            pathBox.Focus();
        }
    }
}
