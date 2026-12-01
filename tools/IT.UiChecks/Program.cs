using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless;
using Avalonia.LogicalTree;
using Avalonia.Platform;
using Avalonia.Threading;
using Echoes.Helpers;
using Echoes.ViewModels;
using Echoes.Views;
using Echoes.Views.Controls;
using System.Text.Json;

// Deliberately retain App.Initialize (compiled real App.axaml), not its startup services.
public sealed class ResourceOnlyApp : Echoes.App
{
    public override void OnFrameworkInitializationCompleted() { }
}
internal static class Program
{
    static readonly List<object> Results = new();
    static int Failed;
    static void Check(string name, bool ok, object? detail = null)
    {
        Results.Add(new { name, status = ok ? "PASS" : "FAIL", detail });
        Console.WriteLine($"{(ok ? "PASS" : "FAIL")} {name}");
        if (!ok) Failed++;
    }
    static void Pump() => Dispatcher.UIThread.RunJobs();
    static Dictionary<string, Dictionary<string, string>> Resources = new();
    static void CheckResources(string language)
        => Check("all-embedded-resources-" + language,
            Resources.All(p => Application.Current!.Resources.TryGetResource(p.Key, null, out var value) && Equals(value, p.Value[language])), Resources.Count);
    static IEnumerable<Control> Tree(Control c) => c.GetLogicalDescendants().OfType<Control>().Prepend(c);
    static string? Label(Control c) => c switch {
        TextBlock t => t.Text, Button b => b.Content as string,
        TabItem t => t.Header as string, _ => null };
    static int Main(string[] args)
    {
        if (args.Length != 3 || args[0] is not ("fresh" or "restore-en" or "restore-zh" or "screenshots"))
        {
            Console.Error.WriteLine("Usage: IT.UiChecks <fresh|restore-en|restore-zh|screenshots> <isolated-data-dir> <result.json|image-dir>");
            return 2;
        }
        // Must precede first ProfileService/LocalizationService access, including App initialization.
        AppStorage.TestDir = Path.GetFullPath(args[1]);
        Directory.CreateDirectory(AppStorage.TestDir);
        try
        {
            var builder = AppBuilder.Configure<ResourceOnlyApp>();
            Console.WriteLine("Initializing Avalonia for " + args[0]);
            if (args[0] == "screenshots") builder = builder.UseSkia().WithInterFont();
            builder.UseHeadless(new AvaloniaHeadlessPlatformOptions
            {
                UseHeadlessDrawing = args[0] != "screenshots"
            }).SetupWithoutStarting();
            AppPlatform.IsMobile = true;
            LocalizationService.ApplySaved();
            if (args[0] == "screenshots") return CaptureScreenshots(args[2]);
            using (var stream = AssetLoader.Open(new Uri("avares://Echoes/Assets/Localization/ui.json")))
                Resources = JsonSerializer.Deserialize<Dictionary<string, Dictionary<string, string>>>(stream)!;
            Check("embedded-catalog-nonempty", Resources.Count > 0);
            CheckResources(LocalizationService.Language);
            string expected = args[0] == "restore-en" ? "en" : "zh-CN";
            Check("saved-language-" + args[0], LocalizationService.Language == expected, LocalizationService.Language);
            Check("profile-isolation", AppStorage.UserDir() == Path.GetFullPath(args[1]), AppStorage.UserDir());
            var vm = new MainViewModel();
            // Keep shell Loaded out of automatic updater, without replacing localization or network tool implementations.
            // Namespace-level egress fencing is mandatory in run.py even if a constructor starts background work.
            vm.UpdateState = UpdateCheckState.Checking;
            var shell = new MobileShellView { DataContext = vm };
            var window = new Window { Width = 420, Height = 850, Content = shell };
            window.Show(); Pump();
            var nav = shell.FindControl<ListBox>("Nav")!;
            var pages = shell.FindControl<Carousel>("Pages")!;
            var about = Tree(shell).OfType<AboutView>().Single();
            Check("real-shell-and-about", about.DataContext == vm && nav.ItemCount > 0, nav.ItemCount);
            if (args[0] != "fresh")
            {
                Check("restored-control-label", ((INavInfo)nav.Items[0]!).Title == LocalizationService.Text("Ping"), ((INavInfo)nav.Items[0]!).Title);
                if (args[0] == "restore-en") vm.SelectChineseCommand.Execute(null);
            }
            else
            {
                var ping = vm.PingVM;
                var pingView = (PingView)ToolViews.ViewIn((Decorator)pages.Items[0]!)!;
                var hostBox = pingView.FindControl<AutoCompleteBox>("HostBox")!;
                const string original = "用户输入.example.invalid / Do not translate 原文";
                hostBox.Text = original; Pump();
                Check("input-binding", ping.TargetHost == original, ping.TargetHost);
                var views = new List<(string tag, Control view)>();
                for (int i = 0; i < nav.ItemCount; i++)
                {
                    Console.WriteLine("Opening page " + ((ListBoxItem)nav.Items[i]!).Tag);
                    nav.SelectedIndex = i; Pump();
                    string tag = ((ListBoxItem)nav.Items[i]!).Tag!.ToString()!;
                    if (tag == "DATA")
                    {
                        foreach (var (name, tool) in new[] { ("HistoryHost", "HISTORY"), ("BackupHost", "BACKUP") })
                        {
                            var dataHost = shell.FindControl<Decorator>(name)!;
                            ToolViews.Fill(dataHost, tool, vm);
                            var v = ToolViews.ViewIn(dataHost)!;
                            Check("create-" + tool, v is UserControl && v.DataContext != null, v.GetType().Name);
                            views.Add((tool, v));
                        }
                    }
                    else
                    {
                        var view = ToolViews.ViewIn((Decorator)pages.Items[i]!)!;
                        Check("create-" + tag, view is UserControl && view.DataContext != null, view.GetType().Name);
                        views.Add((tag, view));
                    }
                    Check("header-" + tag, shell.PageTitle == ((INavInfo)nav.Items[i]!).Title && !string.IsNullOrWhiteSpace(shell.PageTitle), shell.PageTitle);
                }
                views.Add(("ABOUT", about));
                Console.WriteLine("Selecting diagnostic page for language checks");
                nav.SelectedIndex = 1; Pump();
                Console.WriteLine("Collecting localized controls");
                string? zhTitle = shell.PageTitle;
                var samples = views.Select(v => (v.tag, controls: Tree(v.view).Select(c => (control: c, text: Label(c))).Where(x => x.text != null).ToArray())).ToArray();
                var navZh = nav.Items.Cast<INavInfo>().Select(n => n.Title).ToArray();
                // Exercise the actual About button command binding rather than a substitute selector.
                Console.WriteLine("Switching to English");
                Tree(about).OfType<Button>().Single(b => Equals(b.Content, "English")).Command!.Execute(null); Pump();
                Console.WriteLine("English resources applied");
                CheckResources("en");
                Check("language-en", LocalizationService.Language == "en" && vm.SelectedLanguageLabel == "English");
                Check("header-live-en", shell.PageTitle != zhTitle, new { zhTitle, en = shell.PageTitle });
                Check("nav-live-en", nav.Items.Cast<INavInfo>().Select(n => n.Title).Where((t, i) => t != navZh[i]).Any());
                foreach (var sample in samples)
                {
                    var changed = sample.controls.Where(x => Label(x.control) != x.text).Select(x => new { zh = x.text, en = Label(x.control) }).ToArray();
                    Check("real-controls-switch-" + sample.tag, changed.Any(x => Resources.Values.Any(p => p["zh-CN"] == x.zh && p["en"] == x.en)), changed.Take(5).ToArray());
                }
                Check("input-object-preserved-en", ReferenceEquals(vm.PingVM, ping) && hostBox.Text == original && ping.TargetHost == original);
                Tree(about).OfType<Button>().Single(b => Equals(b.Content, "简体中文")).Command!.Execute(null); Pump();
                CheckResources("zh-CN");
                Check("header-switch-back", shell.PageTitle == zhTitle, shell.PageTitle);
                foreach (var sample in samples)
                    Check("controls-switch-back-" + sample.tag, sample.controls.All(x => Label(x.control) == x.text));
                Check("input-object-preserved-zh", ReferenceEquals(vm.PingVM, ping) && hostBox.Text == original && ping.TargetHost == original);
                vm.OpenLicenseCommand.Execute(null); Pump();
                using var license = AssetLoader.Open(new Uri("avares://Echoes/Assets/Localization/LICENSE.txt"));
                using var reader = new StreamReader(license);
                var licenseText = reader.ReadToEnd();
                Check("original-license-opens", vm.IsLicenseOpen && vm.LicenseText.StartsWith(licenseText, StringComparison.Ordinal) && licenseText.StartsWith("MIT License", StringComparison.Ordinal), licenseText.Length);
                Check("third-party-notices-open", vm.LicenseText.Contains("Third-party notices", StringComparison.Ordinal));
                vm.SelectEnglishCommand.Execute(null); Pump();
            }
            ProfileService.Instance.Flush();
            var profile = File.ReadAllText(Path.Combine(AppStorage.TestDir, "echoes.profile.json"));
            Check("profile-language-durable", profile.Contains("app.language") && profile.Contains(LocalizationService.Language), LocalizationService.Language);
            window.Close();
        }
        catch (Exception ex)
        {
            if (args[0] == "screenshots") { Console.Error.WriteLine(ex); return 1; }
            Check("unhandled", false, ex.ToString());
        }
        var report = new { phase = args[0], pid = Environment.ProcessId, passed = Results.Count - Failed, failed = Failed, total = Results.Count, results = Results, limits = "Headless Linux: not Android device/font/touch acceptance; network namespace isolated; App startup services skipped; updater state held Checking." };
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(args[2]))!);
        File.WriteAllText(args[2], JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }));
        Console.WriteLine(JsonSerializer.Serialize(new { report.phase, report.pid, report.passed, report.failed, report.total }));
        return Failed == 0 ? 0 : 1;
    }

    // Documentation images use the real compiled mobile UI. No tool is started, no result is fabricated,
    // and run.py applies the same network isolation and disposable profile as the regression phases.
    static int CaptureScreenshots(string outputDirectory)
    {
        Directory.CreateDirectory(outputDirectory);
        LocalizationService.Select("zh-CN");
        var vm = new MainViewModel { UpdateState = UpdateCheckState.Checking };
        vm.PingVM.TargetHost = "example.com";
        var shell = new MobileShellView { DataContext = vm };
        var window = new Window { Width = 430, Height = 930, Content = shell };
        window.Show();
        Pump();
        var nav = shell.FindControl<ListBox>("Nav")!;
        var split = shell.FindControl<SplitView>("Split")!;

        Save("ping-zh.png");
        split.IsPaneOpen = true;
        Save("home-zh.png");
        split.IsPaneOpen = false;
        nav.SelectedIndex = Enumerable.Range(0, nav.ItemCount)
            .Single(i => Equals(((ListBoxItem)nav.Items[i]!).Tag, "MONITOR"));
        Save("monitor-zh.png");
        vm.IsAboutOpen = true;
        Save("settings-zh.png");
        window.Close();
        Console.WriteLine("Captured 4 mobile UI images; no Android device or network tool was run.");
        return 0;

        void Save(string name)
        {
            Pump();
            using var frame = window.CaptureRenderedFrame()
                ?? throw new InvalidOperationException("The Skia renderer did not produce a frame.");
            frame.Save(Path.Combine(outputDirectory, name), Avalonia.Media.Imaging.PngBitmapEncoderOptions.Default);
        }
    }
}
