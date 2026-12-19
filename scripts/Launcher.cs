using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyTitle("GUTS EDU")]
[assembly: System.Reflection.AssemblyProduct("GUTS EDU")]

internal static class Launcher
{
    [STAThread]
    static int Main()
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(root, @".venv\Scripts\python.exe");
        try
        {
            if (!File.Exists(Path.Combine(root, "main.py")))
                throw new FileNotFoundException("Keep GUTS EDU.exe beside main.py. Use a shortcut to launch it from elsewhere.");
            if (!File.Exists(python))
                throw new FileNotFoundException("The local Python environment is missing. Follow First-time installation in README.md.");
            var info = new ProcessStartInfo(python, "main.py") {
                WorkingDirectory = root, UseShellExecute = false, CreateNoWindow = true
            };
            using (Process app = Process.Start(info))
            {
                app.WaitForExit();
                if (app.ExitCode == 0) return 0;
                throw new ApplicationException("The app exited with code " + app.ExitCode +
                    ". For details, open PowerShell in the project folder and run:\n\n.\\.venv\\Scripts\\python.exe main.py");
            }
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message, "GUTS EDU", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
