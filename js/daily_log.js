let selectedStatus = '';
let selectedMood = '';
let selectedSleep = '';

function setStatus(status) {
    selectedStatus = status;
    document.getElementById('btn-status-free').className = status === 'free' ? 'btn-status selected-free' : 'btn-status';
    document.getElementById('btn-status-relapse').className = status === 'relapse' ? 'btn-status selected-relapse' : 'btn-status';
}

function selectSingleOption(group, el) {
    const parent = document.getElementById(`${group}-options`);
    parent.querySelectorAll('.option-item').forEach(item => item.classList.remove('selected'));
    el.classList.add('selected');
    if (group === 'mood') selectedMood = el.dataset.value;
    if (group === 'sleep') selectedSleep = el.dataset.value;
}

function getCheckedValues(containerId) {
    const inputs = document.querySelectorAll(`#${containerId} input[type="checkbox"]:checked`);
    return Array.from(inputs).map(i => i.value);
}

async function submitDailyLog(e) {
    e.preventDefault();
    if (!selectedStatus) {
        alert('Please select your Daily Nicotine Status first.');
        return;
    }
    if (!selectedMood || !selectedSleep) {
        alert('Please choose your Mood and Sleep Quality ratings before saving.');
        return;
    }

    const payload = {
        date: document.getElementById('log-date').value,
        status: selectedStatus,
        cravings: parseInt(document.getElementById('cravings').value) || 0,
        anxiety: parseInt(document.getElementById('anxiety').value) || 0,
        mood: selectedMood,
        sleep: selectedSleep,
        triggers: getCheckedValues('triggers-group'),
        coping: getCheckedValues('coping-group'),
        physical: getCheckedValues('physical-group'),
        notes: document.getElementById('notes').value.trim(),
    };

    const res = await ApiService.saveLog(payload);
    if (res.status === 'success') {
        window.location.href = 'insights.html';
    } else {
        alert(res.message || 'Error saving log.');
    }
}

window.onload = function () {
    document.getElementById('welcome-user').textContent = 'Personal Recovery Tracker';

    const params = new URLSearchParams(window.location.search);
    document.getElementById('log-date').value = params.get('date') || new Date().toISOString().split('T')[0];

    document.querySelectorAll('.checkbox-label input').forEach(cb => {
        cb.addEventListener('change', function () {
            this.parentElement.classList.toggle('active', this.checked);
        });
    });
};
