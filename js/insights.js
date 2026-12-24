function toggleSidebar() {
    document.body.classList.toggle('sidebar-collapsed');
}

function switchView(viewName) {
    const isTimeline = viewName === 'timeline';
    document.getElementById('panel-insights').classList.toggle('hidden', !isTimeline);
    document.getElementById('panel-guidelines').classList.toggle('hidden', isTimeline);
    document.getElementById('btn-timeline').classList.toggle('active', isTimeline);
    document.getElementById('btn-analytics').classList.toggle('active', !isTimeline);
}

function renderRankList(containerId, data, emptyMsg) {
    const container = document.getElementById(containerId);
    if (!container) return;
    if (!data || !data.length) {
        container.innerHTML = `<div class="empty-state-text">${emptyMsg}</div>`;
        return;
    }
    const maxCount = data[0].count;
    container.innerHTML = data.map(item => {
        const percent = Math.round((item.count / maxCount) * 100);
        return `
            <div style="margin-bottom: 10px;">
                <div style="display:flex; justify-content:space-between; font-size:13px; margin-bottom:4px;">
                    <span style="font-weight:600;">${item.name}</span>
                    <span style="color:#64748B; font-size:12px;">${item.count}x</span>
                </div>
                <div style="height:6px; background:#F1F5F9; border-radius:4px; overflow:hidden;">
                    <div style="width:${percent}%; height:100%; background:#0F766E;"></div>
                </div>
            </div>
        `;
    }).join('');
}

function renderMlPrediction(res) {
    if (!res) return;

    if (res.total_study_records) {
        document.getElementById('dataset-subtitle').textContent =
            `Guided by ${res.total_study_records.toLocaleString()} daily records across ${res.total_participants} participants in the 30-day cessation dataset.`;
    }

    const badge = document.getElementById('ml-risk-badge');
    badge.textContent = res.status_label || 'Strong Resistance Day';
    badge.className = `risk-pill risk-${res.risk_level || 'LOW'}`;

    const chance = res.resistance_chance ?? 80;
    document.getElementById('ml-resistance-text').textContent = `${chance}% Chance to Stay Smoke-Free`;
    const bar = document.getElementById('ml-resistance-bar');
    bar.style.width = `${chance}%`;
    bar.style.background = res.risk_level === 'HIGH' ? '#DC2626' : res.risk_level === 'MODERATE' ? '#D97706' : '#059669';

    document.getElementById('ml-explanation').textContent = res.plain_explanation || '';
    document.getElementById('ml-dataset-compare').textContent = res.dataset_comparison || '';
    document.getElementById('ml-next-craving').textContent = `${res.next_day_craving ?? '--'} / 10`;

    if (res.persona) {
        document.getElementById('ml-persona-name').textContent = res.persona.name || '';
        document.getElementById('ml-persona-strategy').textContent = res.persona.strategy || '';
    }
}

async function runMlSimulation() {
    const cravings = parseInt(document.getElementById('sim-cravings').value);
    const anxiety = parseInt(document.getElementById('sim-anxiety').value);
    document.getElementById('sim-cravings-val').textContent = `${cravings} / 10`;
    document.getElementById('sim-anxiety-val').textContent = `${anxiety} / 10`;

    const data = await ApiService.predictRisk({
        days_smoke_free: parseInt(document.getElementById('sim-days').value) || 1,
        cravings,
        anxiety,
        mood_score: 7,
        sleep_score: parseFloat(document.getElementById('sim-sleep').value) || 7.5,
        trigger_count: parseInt(document.getElementById('sim-triggers').value) || 0,
        coping_count: parseInt(document.getElementById('sim-coping').value) || 0,
    });
    renderMlPrediction(data);
}

async function loadLatestUserPrediction() {
    const username = ApiService.getUsername();
    const data = await ApiService.predictRisk({ username, use_latest: true });
    if (data.input_features) {
        document.getElementById('sim-days').value = data.input_features.days_smoke_free || 1;
        document.getElementById('sim-cravings').value = data.input_features.cravings;
        document.getElementById('sim-anxiety').value = data.input_features.anxiety;
        document.getElementById('sim-sleep').value = String(data.input_features.sleep_score);
        document.getElementById('sim-triggers').value = data.input_features.trigger_count;
        document.getElementById('sim-coping').value = data.input_features.coping_count;
        document.getElementById('sim-cravings-val').textContent = `${data.input_features.cravings} / 10`;
        document.getElementById('sim-anxiety-val').textContent = `${data.input_features.anxiety} / 10`;
    }
    renderMlPrediction(data);
}

window.onload = async function () {
    document.getElementById('welcome-user').textContent = 'Personal Recovery Tracker';

    const [riskData, timelineData, topMetrics] = await Promise.all([
        ApiService.getInsights(),
        ApiService.getTimelineInsights(),
        ApiService.getTopMetrics(),
    ]);

    const cards = [];
    if (timelineData && timelineData.timeline) cards.push(timelineData.timeline);
    if (riskData && riskData.title) cards.push(riskData);
    if (timelineData && Array.isArray(timelineData.additional)) cards.push(...timelineData.additional);

    document.getElementById('active-count').textContent = `${cards.length} active`;
    document.getElementById('insights-list').innerHTML = cards.length
        ? cards.map(c => `
            <div class="insight-card insight-${c.type || 'info'}">
                <div style="font-weight:700; font-size:14px; margin-bottom:4px;">${c.title}</div>
                <div style="font-size:13px; color:#475569;">${c.message}</div>
            </div>
        `).join('')
        : '<div class="empty-state-text">Log a day on the Dashboard or Daily Log to see your recovery stage.</div>';

    renderRankList('list-triggers', topMetrics.triggers, 'No triggers logged yet.');
    renderRankList('list-coping', topMetrics.coping, 'No coping habits logged yet.');
    renderRankList('list-symptoms', topMetrics.symptoms, 'No symptoms logged yet.');

    await loadLatestUserPrediction();
};
