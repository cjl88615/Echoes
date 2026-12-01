using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Platform;

namespace Echoes.Helpers;

/// <summary>Explicit UI resources only. Never translates user data, responses or network error payloads.
/// Resource updates preserve the existing visual tree, view-models and running tool sessions.</summary>
public static class LocalizationService
{
    private const string Setting = "app.language";
    private static readonly Dictionary<string, Dictionary<string, string>> Resources = Load();
    private static readonly Dictionary<string, Dictionary<string, string>> ByEnglish = Index();
    public static string Language { get; private set; } = "zh-CN";
    public static event Action? Changed;

    private static Dictionary<string, Dictionary<string, string>> Load()
    {
        using var stream = AssetLoader.Open(new Uri("avares://Echoes/Assets/Localization/ui.json"));
        using var document = JsonDocument.Parse(stream);
        var result = new Dictionary<string, Dictionary<string, string>>(StringComparer.Ordinal);
        foreach (var entry in document.RootElement.EnumerateObject())
            result[entry.Name] = new Dictionary<string, string>
            {
                ["en"] = entry.Value.GetProperty("en").GetString()!,
                ["zh-CN"] = entry.Value.GetProperty("zh-CN").GetString()!,
            };
        return result; // JsonDocument avoids reflection metadata dependencies in trimmed Android builds.
    }

    private static Dictionary<string, Dictionary<string, string>> Index()
    {
        var result = new Dictionary<string, Dictionary<string, string>>(StringComparer.Ordinal);
        foreach (var pair in Resources.Values) result[pair["en"]] = pair;
        return result;
    }

    public static string Text(string source)
        => ByEnglish.TryGetValue(source, out var pair) && pair.TryGetValue(Language, out var text) ? text : source;

    public static void ApplySaved()
        => Apply(ProfileService.Instance.GetSetting(Setting) == "en" ? "en" : "zh-CN");

    public static void Select(string language)
    {
        if (language is not ("en" or "zh-CN")) throw new ArgumentOutOfRangeException(nameof(language));
        ProfileService.Instance.SetSetting(Setting, language);
        ProfileService.Instance.Flush(); // durable before Android can background/kill the process
        Apply(language);
    }

    private static void Apply(string language)
    {
        Language = language;
        if (Application.Current is { } app)
        {
            var values = Resources.Select(pair => new KeyValuePair<object, object?>(pair.Key, pair.Value[language]));
            // One resource notification for the complete language. Setting 1,700+ keys separately re-evaluated every
            // live DynamicResource for each key, blocking the UI after several tools had been opened.
            if (app.Resources is ResourceDictionary dictionary) dictionary.SetItems(values);
            else foreach (var pair in values) app.Resources[pair.Key] = pair.Value;
        }
        Changed?.Invoke();
    }
}
