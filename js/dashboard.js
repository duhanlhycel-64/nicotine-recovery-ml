let calDate = new Date();
let allLogs = [];
let activeModalDate = '';
let modalStatus = '';

function getTodayStr() {
    return new Date().toISOString().split('T')[0];
}

function setModalStatus(status) {
    modalStatus = status;
    document.getElementById('m-btn-free').className = status === 'free' ? 'btn-status selected-free' : 'btn-status';
    document.getElementById('m-btn-relapse').className = status === 'relapse' ? 'btn-status selected-relapse' : 'btn-status';
}

function openQuickLogModal(dateStr) {
    activeModalDate = dateStr || getTodayStr();
    const existing = allLogs.find(l => l.date === activeModalDate);

    document.getElementById('modal-date-title').textContent = `Daily Record — ${activeModalDate}`;
    const delBtn = document.getElementById('m-delete-btn');

    if (existing) {
        setModalStatus(existing.status || '');
        document.getElementById('m-cravings').value = existing.cravings ?? 0;
        document.getElementById('m-craving-val').textContent = existing.cravings ?? 0;
        document.getElementById('m-anxiety').value = existing.anxiety ?? 0;
        document.getElementById('m-anxiety-val').textContent = existing.anxiety ?? 0;
        document.getElementById('m-mood').value = existing.mood || '';
        document.getElementById('m-sleep').value = existing.sleep || '';
        document.getElementById('m-notes').value = existing.notes || '';
        delBtn.style.display = 'inline-flex';
    } else {
        modalStatus = '';
        document.getElementById('m-btn-free').className = 'btn-status';
        document.getElementById('m-btn-relapse').className = 'btn-status';
        document.getElementById('m-cravings').value = 0;
        document.getElementById('m-craving-val').textContent = '0';
        document.getElementById('m-anxiety').value = 0;
        document.getElementById('m-anxiety-val').textContent = '0';
        document.getElementById('m-mood').value = '';
        document.getElementById('m-sleep').value = '';
        document.getElementById('m-notes').value = '';
        delBtn.style.display = 'none';
    }

    document.getElementById('quick-log-modal').classList.add('open');
}

function closeQuickLogModal() {
    document.getElementById('quick-log-modal').classList.remove('open');
}

async function saveModalLog() {
    if (!modalStatus) {
        alert('Please select whether you were Nicotine-Free or had a Relapse.');
        return;
    }
    const existing = allLogs.find(l => l.date === activeModalDate) || {};
    const payload = {
        date: activeModalDate,
        status: modalStatus,
        cravings: parseInt(document.getElementById('m-cravings').value) || 0,
        anxiety: parseInt(document.getElementById('m-anxiety').value) || 0,
        mood: document.getElementById('m-mood').value || 'None (Stable Mood)',
        sleep: document.getElementById('m-sleep').value || 'Good',
        triggers: existing.triggers || [],
        coping: existing.coping || [],
        physical: existing.physical || [],
        notes: document.getElementById('m-notes').value.trim(),
    };

    const res = await ApiService.saveLog(payload);
    if (res.status === 'success') {
        closeQuickLogModal();
        await initDashboard();
    }
}

async function deleteModalLog() {
    if (!confirm(`Delete entry for ${activeModalDate}?`)) return;
    await ApiService.deleteLog(activeModalDate);
    closeQuickLogModal();
    await initDashboard();
}

function renderCalendar() {
    const grid = document.getElementById('calendar-grid');
    const label = document.getElementById('calendar-month-label');
    const year = calDate.getFullYear();
    const month = calDate.getMonth();

    label.textContent = calDate.toLocaleDateString('en-US', { month: 'long', year: 'numeric' });
    const dayNames = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    grid.innerHTML = dayNames.map(d => `<div class="day-name">${d}</div>`).join('');

    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const todayStr = getTodayStr();
    const logMap = {};
    allLogs.forEach(l => { logMap[l.date] = l; });

    for (let i = 0; i < firstDay; i++) {
        grid.innerHTML += `<div class="empty"></div>`;
    }

    for (let d = 1; d <= daysInMonth; d++) {
        const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
        const log = logMap[dateStr];
        let cls = 'day-num';
        if (dateStr === todayStr) cls += ' is-today';
        if (log) cls += log.status === 'free' ? ' status-free' : ' status-relapse';
        grid.innerHTML += `<div class="${cls}" onclick="openQuickLogModal('${dateStr}')">${d}</div>`;
    }
}

function changeMonth(delta) {
    calDate.setMonth(calDate.getMonth() + delta);
    renderCalendar();
}

function resetCalendarToday() {
    calDate = new Date();
    renderCalendar();
}

async function handleUndo() {
    const res = await ApiService.undoLastLog();
    if (res.status === 'empty') {
        alert('No recent action to undo in this session.');
        return;
    }
    await initDashboard();
}

async function initDashboard() {
    const username = ApiService.getUsername();
    document.getElementById('welcome-user').textContent = 'Personal Recovery Tracker';
    document.getElementById('today-date-label').textContent = new Date().toLocaleDateString('en-US', {
        weekday: 'long', month: 'long', day: 'numeric', year: 'numeric'
    });

    const [progress, logs, mlRes] = await Promise.all([
        ApiService.getProgress(),
        ApiService.getTimeline(),
        ApiService.predictRisk({ username, use_latest: true })
    ]);

    allLogs = logs || [];
    document.getElementById('stat-streak').textContent = `${progress.days_smoke_free || 0}d`;
    document.getElementById('stat-total').textContent = progress.total_logs || 0;
    document.getElementById('stat-relapses').textContent = progress.relapses || 0;

    const mlEl = document.getElementById('stat-ml-risk');
    if (mlRes && mlRes.status_label) {
        mlEl.textContent = `${mlRes.status_label} (${mlRes.resistance_chance}%)`;
        mlEl.style.color = mlRes.risk_level === 'HIGH' ? '#DC2626' : mlRes.risk_level === 'MODERATE' ? '#D97706' : '#059669';
    }

    const todayLog = allLogs.find(l => l.date === getTodayStr());
    const dailyCard = document.getElementById('daily-status-card');
    if (todayLog) {
        dailyCard.classList.add('completed');
        document.getElementById('daily-status-title').textContent = "Today's Record Saved";
        document.getElementById('daily-status-sub').textContent =
            `Status: ${todayLog.status === 'free' ? 'Nicotine-Free' : 'Relapse'} • Cravings: ${todayLog.cravings}/10 • Anxiety: ${todayLog.anxiety}/10`;
    } else {
        dailyCard.classList.remove('completed');
        document.getElementById('daily-status-title').textContent = "No Entry Logged Today";
        document.getElementById('daily-status-sub').textContent = 'Click any date on the calendar or "Quick Log Today" to record your daily status.';
    }

    const listEl = document.getElementById('recent-activity-list');
    if (!allLogs.length) {
        listEl.innerHTML = '<div class="no-activity">No entries yet. Click any date on the calendar to begin.</div>';
    } else {
        listEl.innerHTML = allLogs.slice(0, 5).map(l => `
            <div class="activity-item" style="cursor:pointer;" onclick="openQuickLogModal('${l.date}')">
                <div class="activity-info">
                    <h4>${l.date}</h4>
                    <p>Craving: ${l.cravings}/10 • Anxiety: ${l.anxiety}/10 • Sleep: ${l.sleep || 'N/A'}</p>
                </div>
                <span class="status-badge ${l.status === 'free' ? 'badge-free' : 'badge-relapse'}">
                    ${l.status === 'free' ? 'Smoke-Free' : 'Relapse'}
                </span>
            </div>
        `).join('');
    }

    renderCalendar();
}

window.onload = initDashboard;
