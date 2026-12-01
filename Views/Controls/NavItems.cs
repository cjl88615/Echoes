using System;
using Avalonia;
using Avalonia.Controls;

namespace Echoes.Views.Controls;

public interface INavInfo
{
    string? Group { get; }
    string? Title { get; }
    string? Subtitle { get; }
}

/// <summary>Mobile drawer entry: a ListBoxItem (index-coupled to the page Carousel) plus page metadata.</summary>
public class NavListItem : ListBoxItem, INavInfo
{
    public static readonly StyledProperty<string?> GroupProperty =
        AvaloniaProperty.Register<NavListItem, string?>(nameof(Group));
    public static readonly StyledProperty<string?> TitleProperty =
        AvaloniaProperty.Register<NavListItem, string?>(nameof(Title));
    public static readonly StyledProperty<string?> SubtitleProperty =
        AvaloniaProperty.Register<NavListItem, string?>(nameof(Subtitle));

    public string? Group { get => GetValue(GroupProperty); set => SetValue(GroupProperty, value); }
    public string? Title { get => GetValue(TitleProperty); set => SetValue(TitleProperty, value); }
    public string? Subtitle { get => GetValue(SubtitleProperty); set => SetValue(SubtitleProperty, value); }

    protected override Type StyleKeyOverride => typeof(ListBoxItem);
}
