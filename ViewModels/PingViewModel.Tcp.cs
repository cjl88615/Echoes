using Echoes.Helpers;
using System;
using System.Diagnostics;
using System.Net;
using System.Threading;
using System.Threading.Tasks;

namespace Echoes.ViewModels;

// TCP mode: a TCP connect to host:port every interval, timed SYN → SYN/ACK, then closed (TcpPinger). Same statistics,
// graph, log and up / down alerts as ICMP ping; a refused connection, a silent drop and a failed DNS lookup each say so.
public partial class PingViewModel
{
    /// <summary>Replaces the network in TCP mode (tests): (address, port, timeoutMs, token) → result.</summary>
    internal Func<IPAddress, int, int, CancellationToken, Task<TcpPinger.Result>>? TcpProbe { get; set; }

    private async Task RunTcpLoop(string host, int port, IpPreference ip, NetIface? via, CancellationToken token)
    {
        IPAddress addr;
        try
        {
            addr = await ResolveVia(host, ip, via, token);
        }
        catch (OperationCanceledException) { return; }
        catch (Exception ex)
        {
            UpdateLog("Error: " + ex.Message, token);
            return;
        }

        string ep = PingTarget.Endpoint(addr, port);
        string label = host + ":" + port;
        UpdateLog($"TCP PING {host} ({addr}) port {port}{From(via, addr).TrimEnd(':')}: connect time, SYN to SYN/ACK", token);
        NoteIpMismatch(host, addr, ip, token);

        var probe = TcpProbe ?? ((a, p, timeout, ct) => TcpPinger.ConnectAsync(a, p, timeout, ct, via));
        bool finished = false;
        for (long seq = 1; !token.IsCancellationRequested; seq++)
        {
            var s = _settings;
            long t0 = Stopwatch.GetTimestamp();
            _sent++;

            TcpPinger.Result r;
            try { r = await probe(addr, port, s.TimeoutMs, token); }
            catch (OperationCanceledException) { break; }
            if (token.IsCancellationRequested) break;

            string ms = Ms(r.Ms);
            switch (r.Status)
            {
                case TcpPinger.Status.Connected:
                    _received++;
                    UpdateLog((LocalizationService.Language == "zh-CN" ? $"已连接 {ep}: seq={seq} time={ms} ms" : $"Connected to {ep}: seq={seq} time={ms} ms"), token);
                    break;
                case TcpPinger.Status.Refused:
                    UpdateLog((LocalizationService.Language == "zh-CN" ? $"{ep} 拒绝连接: seq={seq} time={ms} ms（RST：主机在线，端口关闭）" : $"Refused by {ep}: seq={seq} time={ms} ms (RST: host up, port closed)"), token);
                    break;
                case TcpPinger.Status.Rejected:
                    UpdateLog((LocalizationService.Language == "zh-CN" ? $"{r.From} 拒绝请求: seq={seq} ({r.Detail})" : $"Rejected by {r.From}: seq={seq} ({r.Detail})"), token);
                    break;
                case TcpPinger.Status.Timeout:
                    // the timeout set, unless the system gave up sooner (Windows caps a single SYN's wait at ~3 s)
                    int waited = r.Ms + 50 < s.TimeoutMs ? (int)Math.Round(r.Ms / 100) * 100 : s.TimeoutMs;
                    UpdateLog((LocalizationService.Language == "zh-CN" ? $"{ep} 超时: seq={seq}（{PingSettings.Seconds(Math.Max(100, waited))} 内无响应：丢弃或过滤）" : $"Timeout {ep}: seq={seq} (no answer in {PingSettings.Seconds(Math.Max(100, waited))}: dropped or filtered)"), token);
                    break;
                case TcpPinger.Status.Unreachable:
                    UpdateLog(r.From is { } router
                        ? $"From {router}: seq={seq} {r.Detail} (to {ep})"
                        : (LocalizationService.Language == "zh-CN" ? $"{ep} 不可达: seq={seq} ({r.Detail})" : $"Unreachable {ep}: seq={seq} ({r.Detail})"), token);
                    break;
                case TcpPinger.Status.LocalError:
                    UpdateLog((LocalizationService.Language == "zh-CN" ? $"未发送: seq={seq} ({r.Detail})" : $"Not sent: seq={seq} ({r.Detail})"), token);
                    break;
                case TcpPinger.Status.Unsupported:
                    // no later probe can work (no IPv6 here): one clear error, not one per interval
                    _sent--;
                    UpdateLog((LocalizationService.Language == "zh-CN" ? $"错误：无法连接 {addr}: {r.Detail}。" : $"Error: can't connect to {addr}: {r.Detail}."), token);
                    return;
                default:
                    UpdateLog((LocalizationService.Language == "zh-CN" ? $"{ep} 失败: seq={seq} ({r.Detail})" : $"Failed {ep}: seq={seq} ({r.Detail})"), token);
                    break;
            }

            UpdateStats(token, label, r.Success ? r.Ms : double.NaN, tcp: true);
            HandleAlerts(r.Success);

            if (s.Count > 0 && seq >= s.Count) { finished = true; break; }
            await WaitInterval(t0, token);
        }
        if (finished) LogSummary(token);
    }
}
