using CommunityToolkit.Mvvm.Input;
using Echoes.Helpers;

namespace Echoes.ViewModels;

public partial class MainViewModel
{
    public string SelectedLanguageLabel => LocalizationService.Language == "en" ? "English" : "简体中文";

    [RelayCommand]
    private void SelectChinese() => SelectLanguage("zh-CN");

    [RelayCommand]
    private void SelectEnglish() => SelectLanguage("en");

    private void SelectLanguage(string language)
    {
        LocalizationService.Select(language);
        OnPropertyChanged(nameof(SelectedLanguageLabel));
        OnPropertyChanged(nameof(UpdateBadge));
        CopyInfoLabel = LocalizationService.Text("Copy info");
        CopyLogLabel = LocalizationService.Text("Copy log");
        // Only existing view-models are touched: no lazy tool is instantiated and no task is stopped.
        _pingVM?.RefreshLanguage();
    }
}
