function switchProgressView(view) {
    document.getElementById('view-charts').classList.toggle('active', view === 'charts');
    document.getElementById('view-history').classList.toggle('active', view === 'history');
    document.getElementById('tab-charts').classList.toggle('active', view === 'charts');
    document.getElementById('tab-history').classList.toggle('active', view === 'history');
}

window.onload = async function () {
    const username = ApiService.getUsername();
    document.getElementById('welcome-user').textContent = 'Personal Recovery Tracker';

    const [logs, mlMeta] = await Promise.all([
        ApiService.getTimeline(),
        ApiService.predictRisk({ username, use_latest: true })
    ]);

    const sorted = [...(logs || [])].sort((a, b) => a.date.localeCompare(b.date));
    const labels = sorted.length ? sorted.map(l => l.date) : ['Day 1'];
    const cravings = sorted.length ? sorted.map(l => l.cravings) : [0];
    const anxiety = sorted.length ? sorted.map(l => l.anxiety) : [0];

    const forecastLabels = [...labels, 'Tomorrow (ML Forecast)'];
    const forecastCravings = [...cravings, null];
    const forecastLine = new Array(Math.max(0, cravings.length - 1)).fill(null);
    if (cravings.length) forecastLine.push(cravings[cravings.length - 1]);
    forecastLine.push(mlMeta.next_day_craving ?? null);

    const benchMap = (mlMeta.benchmarks && mlMeta.benchmarks.avg_craving_by_day) || {};
    const benchmarkLine = forecastLabels.map((_, idx) => benchMap[String(idx + 1)] ?? benchMap[idx + 1] ?? null);

    new Chart(document.getElementById('trendChart'), {
        type: 'line',
        data: {
            labels: forecastLabels,
            datasets: [
                { label: 'Your Craving Score', data: forecastCravings, borderColor: '#0F766E', backgroundColor: 'rgba(15,118,110,0.08)', tension: 0.3, fill: true },
                { label: 'ML Next-Day Forecast', data: forecastLine, borderColor: '#2563EB', borderDash: [4, 4], pointRadius: 5, tension: 0.3 },
                { label: 'Your Anxiety Score', data: [...anxiety, null], borderColor: '#D97706', tension: 0.3 },
                { label: 'Dataset Avg Craving', data: benchmarkLine, borderColor: '#94A3B8', borderDash: [6, 6], tension: 0.3 }
            ]
        },
        options: { responsive: true, maintainAspectRatio: false, scales: { y: { min: 0, max: 10 } } }
    });

    const freeCount = sorted.filter(l => l.status === 'free').length;
    const relapseCount = sorted.filter(l => l.status === 'relapse').length;

    new Chart(document.getElementById('statusChart'), {
        type: 'doughnut',
        data: {
            labels: ['Smoke-Free Days', 'Relapses'],
            datasets: [{ data: [freeCount || 1, relapseCount], backgroundColor: ['#059669', '#DC2626'] }]
        },
        options: { responsive: true, maintainAspectRatio: false }
    });

    const sleepCounts = { 'Very Good': 0, 'Good': 0, 'Poor': 0, 'Very Poor': 0 };
    sorted.forEach(l => { if (sleepCounts[l.sleep] !== undefined) sleepCounts[l.sleep]++; });

    new Chart(document.getElementById('sleepChart'), {
        type: 'bar',
        data: {
            labels: Object.keys(sleepCounts),
            datasets: [{ label: 'Days', data: Object.values(sleepCounts), backgroundColor: '#2563EB', borderRadius: 6 }]
        },
        options: { responsive: true, maintainAspectRatio: false }
    });

    const timelineEl = document.getElementById('timeline-list');
    if (!logs || !logs.length) {
        timelineEl.innerHTML = '<div class="empty-state-text">No logs recorded yet.</div>';
    } else {
        timelineEl.innerHTML = logs.map((l, idx) => `
            <div class="timeline-card">
                <div class="tc-content">
                    <div class="tc-day-label">${l.date} ${idx === 0 ? '<span class="badge-tag tag-latest" style="margin-left:8px;">Latest</span>' : ''}</div>
                    <div class="tc-date">Craving: ${l.cravings}/10 • Anxiety: ${l.anxiety}/10 • Mood: ${l.mood} • Sleep: ${l.sleep}</div>
                </div>
                <span class="badge-tag ${l.status === 'free' ? 'tag-status-good' : 'tag-status-bad'}">
                    ${l.status === 'free' ? 'Nicotine-Free' : 'Relapse'}
                </span>
            </div>
        `).join('');
    }
};
