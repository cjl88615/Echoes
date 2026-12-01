using System;
using System.Collections.Generic;
using System.Threading;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Media;
using Echoes.Helpers;
using Echoes.ViewModels;

namespace Echoes.Views;

/// <summary>Creates a tool only on first visit and keeps its view and input state across navigation.</summary>
internal static class ToolViews
{
    /// <summary>
    /// The per-visit refresh of live data in the Android shell. History (cheap, skipped when nothing changed) is reloaded
    /// before the page shows. The others enumerate the network interfaces on the UI thread — tens of ms each with many
    /// (virtual) adapters, and Web Server does it two or three times — so they run once the switched-to page has been
    /// laid out and drawn (Background is below layout / render): the page appears at once, its address lists follow.
    /// </summary>
    public static void RefreshAfterRender(MainViewModel vm, string tool, string where)
    {
        if (tool == "DATA")   // merged HISTORY + BACKUP tab
        {
            Run(vm, tool, where);
            return;
        }
        if (tool is "CURL" or "WEB SERVER" or "PROXY" && AddressesMayHaveChanged(tool))
            Avalonia.Threading.Dispatcher.UIThread.Post(() => Run(vm, tool, where), Avalonia.Threading.DispatcherPriority.Background);

        static void Run(MainViewModel vm, string tool, string where)
        {
            // Guarded like Fill: a VM getter that failed to construct there throws again here.
            try
            {
                switch (tool)
                {
                    case "CURL": vm.CurlVM.RefreshInterfaces(); break;
                    case "DATA": vm.HistoryVM.Reload(); break;
                    case "WEB SERVER": vm.WebServerVM.RefreshAddressesCommand.Execute(null); break;
                    case "PROXY": vm.ProxyVM.RefreshAddressesCommand.Execute(null); break;
                }
            }
            catch (Exception ex) { CrashLog.Write(where, ex); }
        }
    }

    // Switching back and forth between tools listed the adapters again on every visit (a hitch right after the page drew).
    // A tool's addresses are listed again when the network changed since its last listing (the system's address-changed
    // event), and in any case after AddressesMaxAge: where that event doesn't come, a list is never older than that.
    private static readonly TimeSpan AddressesMaxAge = TimeSpan.FromSeconds(30);
    private static int s_netEpoch;
    private static bool s_netHooked;
    private static readonly Dictionary<string, (int Epoch, long At)> s_listed = new();

    private static bool AddressesMayHaveChanged(string key)
    {
        if (!s_netHooked)
        {
            s_netHooked = true;
            try { System.Net.NetworkInformation.NetworkChange.NetworkAddressChanged += (_, _) => Interlocked.Increment(ref s_netEpoch); }
            catch { /* not on this platform: the age rule alone */ }
        }
        int epoch = Volatile.Read(ref s_netEpoch);
        long now = Environment.TickCount64;
        if (s_listed.TryGetValue(key, out var last) && last.Epoch == epoch && now - last.At < (long)AddressesMaxAge.TotalMilliseconds)
            return false;
        s_listed[key] = (epoch, now);
        return true;
    }

    /// <summary>Builds the tool in an empty host and reuses it on later visits.</summary>
    public static void Fill(Decorator host, string tool, MainViewModel vm)
    {
        if (host.Child is not null) return;
        try
        {
            var view = Create(tool, vm);
            host.Child = view is not null && AppPlatform.IsMobile ? PhonePage(view) : view;
        }
        catch (Exception ex)
        {
            // A throwing view-model constructor used to surface as a binding error on a blank page;
            // keep it contained to that tool instead of letting it escape a SelectionChanged handler.
            CrashLog.Write($"ToolViews.Create({tool})", ex);
            var error = new TextBlock
            {
                Text = $"{tool} failed to load: {ex.Message}",
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(16),
            };
            // the design token (Styles/Tokens.axaml), following light / dark switches
            error.Bind(TextBlock.ForegroundProperty, error.GetResourceObservable("Danger"));
            host.Child = error;
        }
    }

    // A phone page is laid out at the screen's height, but never below this: in landscape, or with the keyboard over half
    // the screen, a page squeezed into what was left clipped its lower fields and buttons out of reach. Below it the page
    // scrolls as a whole (the shell brings the focused box above the keyboard); from it up the page is exactly the screen,
    // laid out as before. A tool that already scrolls as a whole is left as it is.
    private const double PhoneMinHeight = 600;

    private static Control PhonePage(Control view)
    {
        // a page that scrolls as a whole already, and cURL, whose web preview is a native view (a scroller can't clip one)
        if (view is UserControl { Content: ScrollViewer } or CurlView) return view;
        var frame = new Decorator { Child = view, Height = PhoneMinHeight };
        var page = new ScrollViewer
        {
            Content = frame,
            HorizontalScrollBarVisibility = Avalonia.Controls.Primitives.ScrollBarVisibility.Disabled,
            VerticalScrollBarVisibility = Avalonia.Controls.Primitives.ScrollBarVisibility.Auto,
        };
        page.Classes.Add(PhonePageClass);
        page.PropertyChanged += (_, e) =>
        {
            if (e.Property == ScrollViewer.ViewportProperty)
                frame.Height = Math.Max(PhoneMinHeight, page.Viewport.Height);
        };
        return page;
    }

    private const string PhonePageClass = "phonePage";

    /// <summary>The tool view a page host holds (on a phone it sits inside the page's scroller).</summary>
    public static Control? ViewIn(Decorator host)
        => host.Child is ScrollViewer { Content: Decorator { Child: Control view } } page && page.Classes.Contains(PhonePageClass)
            ? view : host.Child;

    // Keyed by the mobile navigation Tag. The VMs come from MainViewModel's lazy getters (the one
    // source of VMs); TELEGRAM BOT, SPEED TEST, TLS and SOCKET have no slot there and own their VM (the view,
    // kept by its host for the session, keeps it alive): they save each change at once (Telegram's debounced save is
    // flushed through TgViewModel.FlushAll), so MainViewModel.FlushPersistence has nothing of theirs to write.
    private static Control? Create(string tool, MainViewModel vm) => tool switch
    {
        "PING" => new PingView { DataContext = vm.PingVM },
        "DOCTOR" => new DoctorView { DataContext = vm.DoctorVM },
        "DNS" => new DnsView { DataContext = vm.DnsVM },
        "CURL" => new CurlView { DataContext = vm.CurlVM },
        "IP INFO" => new IpInfoView { DataContext = vm.IpInfoVM },
        "CHECK-HOST" => new CheckHostView { DataContext = vm.CheckHostVM },
        "CLOUDFLARE" => new CloudflareView { DataContext = vm.CloudflareVM },
        "HETZNER" => new HetznerView { DataContext = vm.HetznerVM },
        "SCANNER" => new PortScannerView { DataContext = vm.PortScannerVM },
        "WEB SERVER" => new WebServerView { DataContext = vm.WebServerVM },
        "PROXY" => new ProxyView { DataContext = vm.ProxyVM },
        "NETWORK" => new NetworkInfoView { DataContext = vm.NetworkVM },
        "CAPTURE" => new CaptureView { DataContext = new CaptureViewModel() },
        "DEVICE" => new DeviceView { DataContext = new DeviceViewModel(vm.CurrentVersion) },
        "MONITOR" => new MonitorView { DataContext = vm.MonitorVM },
        "SSH" => new SshView { DataContext = vm.SshVM },
        "TELEGRAM BOT" => new TgView { DataContext = new TgViewModel() },
        "SPEED TEST" => new SpeedTestView { DataContext = new SpeedTestViewModel() },
        "TLS" => new TlsView { DataContext = new TlsViewModel() },
        "SOCKET" => new SocketView { DataContext = new SocketViewModel() },
        "STRING LAB" => new StringLabView { DataContext = vm.StringTool },
        "NOTES" => new NoteView { DataContext = vm.NoteVM },
        "HISTORY" => new HistoryView { DataContext = vm.HistoryVM },
        "BACKUP" => new BackupView { DataContext = vm.BackupVM },
        _ => null,
    };

}
