

const API_BASE_URL = 'http://127.0.0.1:5000/api';

const ApiService = {
    getUsername() {
        return 'default_user';
    },


    async login(username, password) {
        const res = await fetch(`${API_BASE_URL}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password }),
        });
        return res.json();
    },

    async signup(username, password, email) {
        const res = await fetch(`${API_BASE_URL}/signup`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password, email }),
        });
        return res.json();
    },

    async saveLog(logData) {
        const username = this.getUsername();
        const res = await fetch(`${API_BASE_URL}/log`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ...logData, username }),
        });
        return res.json();
    },

    async deleteLog(date) {
        const username = this.getUsername();
        const res = await fetch(`${API_BASE_URL}/log?username=${encodeURIComponent(username)}&date=${encodeURIComponent(date)}`, {
            method: 'DELETE',
        });
        return res.json();
    },

    async undoLastLog() {
        const username = this.getUsername();
        const res = await fetch(`${API_BASE_URL}/undo`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username }),
        });
        return res.json();
    },

    async getTimeline() {
        const username = this.getUsername();
        const res = await fetch(`${API_BASE_URL}/timeline?username=${encodeURIComponent(username)}`);
        return res.json();
    },

    async getProgress() {
        const username = this.getUsername();
        const res = await fetch(`${API_BASE_URL}/progress?username=${encodeURIComponent(username)}`);
        return res.json();
    },

    async getInsights() {
        const username = this.getUsername();
        const res = await fetch(`${API_BASE_URL}/insights?username=${encodeURIComponent(username)}`);
        return res.json();
    },

    async getTimelineInsights() {
        const username = this.getUsername();
        const res = await fetch(`${API_BASE_URL}/insights/timeline?username=${encodeURIComponent(username)}`);
        return res.json();
    },

    async getTopMetrics() {
        const username = this.getUsername();
        const res = await fetch(`${API_BASE_URL}/insights/top-metrics?username=${encodeURIComponent(username)}`);
        return res.json();
    },

    async predictRisk(payload) {
        const res = await fetch(`${API_BASE_URL}/ml/predict-risk`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        return res.json();
    }
};
