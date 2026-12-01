using Echoes.Helpers;
namespace Echoes.ViewModels;

public partial class PingViewModel
{
    internal void RefreshLanguage()
    {
        OnPropertyChanged(nameof(HostPlaceholder));
        OnPropertyChanged(nameof(EmptyHint));
        // A locale switch does not cancel the active probe or clear its historical log.
    }
}
