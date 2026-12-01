using Echoes.Helpers;

namespace Echoes.Tests;

// BackgroundGuard is process-wide. Do not replace its platform hook while another test is running a tool.
[CollectionDefinition(BackgroundGuardCollection.Name, DisableParallelization = true)]
public sealed class BackgroundGuardCollection
{
    public const string Name = "Background guard";
}

[Collection(BackgroundGuardCollection.Name)]
public sealed class BackgroundGuardTests : IDisposable
{
    private readonly RecordingGuard _host = new();
    private readonly List<string> _acquired = new();

    public BackgroundGuardTests() => BackgroundGuard.Register(_host);

    private void Acquire(string reason, GuardKind kind = GuardKind.Waits)
    {
        _acquired.Add(reason);
        BackgroundGuard.Acquire(reason, kind);
    }

    public void Dispose()
    {
        // Also clean up after an assertion fails; an unmatched cleanup is deliberately harmless.
        foreach (string reason in _acquired) BackgroundGuard.Release(reason);
        BackgroundGuard.Register(new RecordingGuard());
    }

    [Fact]
    public void An_unmatched_release_does_not_stop_another_tools_background_service()
    {
        Acquire("Monitor", GuardKind.Ticks);

        BackgroundGuard.Release("Scanner");

        Assert.Equal(0, _host.ReleaseCount);
        Assert.Equal((true, false), _host.LastNeeds);
        BackgroundGuard.Release("Monitor");
        Assert.Equal(1, _host.ReleaseCount);
    }

    [Fact]
    public void Duplicate_cleanup_does_not_release_a_remaining_tool()
    {
        Acquire("Sharing");
        Acquire("Monitor", GuardKind.Ticks);
        BackgroundGuard.Release("Sharing");

        BackgroundGuard.Release("Sharing");

        Assert.Equal(0, _host.ReleaseCount);
        Assert.Equal("Monitor", _host.Text);
        Assert.Equal((true, false), _host.LastNeeds);
        BackgroundGuard.Release("Monitor");
        Assert.Equal(1, _host.ReleaseCount);
    }

    [Fact]
    public void A_boot_handoff_does_not_drop_the_running_monitors_cpu_requirement()
    {
        Acquire("Starting monitoring");
        Acquire("Monitoring targets", GuardKind.Ticks);

        BackgroundGuard.Release("Starting monitoring");

        Assert.Equal(1, _host.AcquireCount);
        Assert.Equal(0, _host.ReleaseCount);
        Assert.Equal((true, false), _host.LastNeeds);
        Assert.Equal("Monitoring targets", _host.Text);
    }

    [Fact]
    public void Repeated_acquires_with_the_same_reason_still_need_matching_releases()
    {
        Acquire("Monitor", GuardKind.Ticks);
        Acquire("Monitor", GuardKind.Ticks);

        BackgroundGuard.Release("Monitor");

        Assert.Equal(1, _host.AcquireCount);
        Assert.Equal(0, _host.ReleaseCount);
        Assert.Equal("Monitor", _host.Text);
        BackgroundGuard.Release("Monitor");
        Assert.Equal(1, _host.ReleaseCount);
    }

    [Fact]
    public void Reacquire_retries_a_cpu_requirement_the_platform_rejected()
    {
        _host.FailNextNeeds = true;
        Acquire("Scan", GuardKind.Finite);
        Assert.Equal(0, _host.AcquireCount);

        BackgroundGuard.Reacquire();

        Assert.Equal(2, _host.NeedsCount);
        Assert.Equal((true, true), _host.LastNeeds);
        Assert.Equal(1, _host.AcquireCount);
        Assert.Equal("Scan", _host.Text);
    }

    [Fact]
    public void A_failed_requirement_update_is_retried_on_the_next_job_change()
    {
        Acquire("Sharing");
        _host.FailNextNeeds = true;
        Acquire("Monitor", GuardKind.Ticks);
        Assert.Equal((false, false), _host.LastNeeds);

        BackgroundGuard.Release("Sharing");

        Assert.Equal(3, _host.NeedsCount);
        Assert.Equal((true, false), _host.LastNeeds);
        Assert.Equal("Monitor", _host.Text);
        Assert.Equal(0, _host.ReleaseCount);
    }

    [Fact]
    public void Returning_to_foreground_retries_an_update_without_acquiring_the_service_twice()
    {
        Acquire("Sharing");
        _host.FailNextNeeds = true;
        Acquire("Monitor", GuardKind.Ticks);
        Assert.Equal((false, false), _host.LastNeeds);
        Assert.Equal(1, _host.AcquireCount);

        BackgroundGuard.Reacquire();

        Assert.Equal(3, _host.NeedsCount);
        Assert.Equal((true, false), _host.LastNeeds);
        Assert.Equal("Sharing · Monitor", _host.Text);
        Assert.Equal(1, _host.AcquireCount);
        Assert.Equal(0, _host.ReleaseCount);
    }

    [Fact]
    public void Stopping_a_finite_job_leaves_a_waiting_server_without_a_cpu_requirement()
    {
        Acquire("Sharing");
        Acquire("Scan", GuardKind.Finite);
        Assert.Equal((true, true), _host.LastNeeds);

        BackgroundGuard.Release("Scan");

        Assert.Equal((false, false), _host.LastNeeds);
        Assert.Equal("Sharing", _host.Text);
        Assert.Equal(0, _host.ReleaseCount);
    }

    private sealed class RecordingGuard : IBackgroundGuard
    {
        public int AcquireCount;
        public int ReleaseCount;
        public int NeedsCount;
        public bool FailNextNeeds;
        public string? Text;
        public (bool Cpu, bool Finite) LastNeeds;

        public void Acquire(string reason) { AcquireCount++; Text = reason; }
        public void Release() => ReleaseCount++;
        public void Update(string reason) => Text = reason;

        public void Needs(bool cpu, bool finite)
        {
            NeedsCount++;
            if (FailNextNeeds)
            {
                FailNextNeeds = false;
                throw new InvalidOperationException("Simulated rejected platform requirement");
            }
            LastNeeds = (cpu, finite);
        }
    }
}
