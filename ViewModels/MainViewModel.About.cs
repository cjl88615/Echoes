using System;
using System.Threading.Tasks;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using Echoes.Helpers;

namespace Echoes.ViewModels;

public enum UpdateCheckState { NotChecked, Checking, UpToDate, Available, Failed }

// The About box (the ⓘ in the desktop top bar, "About" in the phone drawer): version, the update check, links, and the
// platform details a bug report needs. Both shells host the same AboutView over their content.
public partial class MainViewModel
{
    private const string RepoUrl = "https://github.com/cjl88615/Echoes";

    // A good answer is reused for a while; the box re-checks on open after this, or after a failure.
    private static readonly TimeSpan RecheckAfter = TimeSpan.FromMinutes(30);
    private DateTime _lastUpdateCheck;

    [ObservableProperty] private bool _isAboutOpen;

    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(IsCheckingUpdate), nameof(IsUpToDate), nameof(IsUpdateCheckFailed),
                              nameof(IsUpdateBadgeAccent), nameof(UpdateBadge))]
    private UpdateCheckState _updateState;

    [ObservableProperty] private string _updateDetail = LocalizationService.Text("Not checked yet");
    [ObservableProperty] private string? _updateDetailTip;
    [ObservableProperty] private string _copyInfoLabel = LocalizationService.Text("Copy info");
    [ObservableProperty] private string _copyLogLabel = LocalizationService.Text("Copy log");

    public bool IsCheckingUpdate => UpdateState == UpdateCheckState.Checking;
    public bool IsUpToDate => UpdateState == UpdateCheckState.UpToDate;
    public bool IsUpdateCheckFailed => UpdateState == UpdateCheckState.Failed;
    public bool IsUpdateBadgeAccent => UpdateState == UpdateCheckState.Available;

    public string UpdateBadge => UpdateState switch
    {
        UpdateCheckState.Checking => LocalizationService.Text("Checking…"),
        UpdateCheckState.UpToDate => LocalizationService.Text("Up to date"),
        UpdateCheckState.Available => LocalizationService.Text("Update available"),
        UpdateCheckState.Failed => LocalizationService.Text("Check failed"),
        _ => LocalizationService.Text("Not checked"),
    };

    /// <summary>False in an app store's build (<see cref="AppInfo.IsStoreBuild"/>): the update section and the Releases link are hidden.</summary>
    public bool ShowUpdates => !AppInfo.IsStoreBuild;

    public string PlatformText => AppInfo.Platform;
    public string RuntimeText => AppInfo.Runtime;
    public string UiText => AppInfo.Ui;
    public bool CanOpenDataFolder => LinkHelper.CanOpenFolder;
    /// <summary>A phone can't open the data folder, so the errors Echoes recorded are copied from here instead.</summary>
    public bool CanCopyLog => !LinkHelper.CanOpenFolder;
    public string DataFolder => AppStorage.UserDir();

    [RelayCommand]
    private void OpenAbout()
    {
        IsAboutOpen = true;
        _ = CheckForUpdatesIfStale();
    }

    /// <summary>Automatic: a fresh answer from this run is kept as is; none yet, a failed one or an old one is re-checked.
    /// (The shell's Loaded comes again with every new Android activity: it asked GitHub again each time.)</summary>
    public Task CheckForUpdatesIfStale()
        => UpdateState is UpdateCheckState.NotChecked or UpdateCheckState.Failed
           || (UpdateState is not UpdateCheckState.Checking && DateTime.Now - _lastUpdateCheck > RecheckAfter)
            ? CheckForUpdatesAsync()
            : Task.CompletedTask;

    [RelayCommand]
    private void CloseAbout() => IsAboutOpen = false;

    [RelayCommand]
    private Task CheckUpdatesNow() => CheckForUpdatesAsync();

    [RelayCommand]
    private void OpenIssues() => OpenUrl(RepoUrl + "/issues/new");

    [RelayCommand]
    private void OpenLicense() => IsLicenseOpen = !IsLicenseOpen;

    [ObservableProperty] private bool _isLicenseOpen;
    public string LicenseText
    {
        get
        {
            using var stream = Avalonia.Platform.AssetLoader.Open(new Uri("avares://Echoes/Assets/Localization/LICENSE.txt"));
            using var reader = new System.IO.StreamReader(stream);
            string license = reader.ReadToEnd();
            using var notices = Avalonia.Platform.AssetLoader.Open(new Uri("avares://Echoes/Assets/Localization/THIRD-PARTY-NOTICES.txt"));
            using var noticeReader = new System.IO.StreamReader(notices);
            return license + Environment.NewLine + Environment.NewLine + noticeReader.ReadToEnd();
        }
    }

    [RelayCommand]
    private void OpenPrivacy() => OpenUrl(RepoUrl + "/blob/master/PRIVACY.md");

    [RelayCommand]
    private void OpenDataFolderInShell() => LinkHelper.OpenFolder(DataFolder);

    [RelayCommand]
    private async Task CopyInfo()
    {
        await ClipboardHelper.SetTextAsync(AppInfo.Summary(CurrentVersion));
        CopyInfoLabel = LocalizationService.Text("Copied");
        await Task.Delay(1500);
        CopyInfoLabel = LocalizationService.Text("Copy info");
    }

    // The version and platform, then the end of the crash log (secrets are already left out of it): what a bug report needs
    // from a phone, where the log file can't be opened.
    [RelayCommand]
    private async Task CopyLog()
    {
        string log = await Task.Run(() => CrashLog.ReadTail());
        if (log.Length == 0)
        {
            CopyLogLabel = LocalizationService.Text("No errors");
        }
        else
        {
            await ClipboardHelper.SetTextAsync(AppInfo.Summary(CurrentVersion) + Environment.NewLine + Environment.NewLine + log);
            CopyLogLabel = LocalizationService.Text("Copied");
        }
        await Task.Delay(1500);
        CopyLogLabel = LocalizationService.Text("Copy log");
    }
}
