/**
 * Fall Detection System — Admin Dashboard Charts
 * Uses Chart.js for analytics visualization
 */

document.addEventListener('DOMContentLoaded', function () {
    initAdminCharts();
    initEditModals();
    initDeleteConfirmations();
});


/**
 * Initialize Chart.js charts for admin dashboard
 */
function initAdminCharts() {
    const dailyCanvas = document.getElementById('dailyChart');
    const weeklyCanvas = document.getElementById('weeklyChart');

    if (!dailyCanvas && !weeklyCanvas) return;

    // Fetch stats from API
    fetch('/admin/api/stats')
        .then(function (response) { return response.json(); })
        .then(function (stats) {
            if (dailyCanvas) renderDailyChart(dailyCanvas, stats.daily || []);
            if (weeklyCanvas) renderWeeklyChart(weeklyCanvas, stats.weekly || []);
        })
        .catch(function (err) {
            console.error('Failed to load chart data:', err);
        });
}


/**
 * Render falls per day bar chart
 */
function renderDailyChart(canvas, data) {
    // Reverse to show chronological order
    data = data.reverse();

    const labels = data.map(function (d) {
        const parts = d.day.split('-');
        return parts[1] + '/' + parts[2];
    });
    const values = data.map(function (d) { return d.count; });

    new Chart(canvas, {
        type: 'bar',
        data: {
            labels: labels.length > 0 ? labels : ['No data'],
            datasets: [{
                label: 'Falls Detected',
                data: values.length > 0 ? values : [0],
                backgroundColor: 'rgba(59, 130, 246, 0.7)',
                borderColor: 'rgba(59, 130, 246, 1)',
                borderWidth: 1,
                borderRadius: 6,
                barThickness: 32
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    backgroundColor: '#1E293B',
                    titleFont: { family: 'Poppins', size: 12 },
                    bodyFont: { family: 'Poppins', size: 12 },
                    padding: 12,
                    cornerRadius: 8
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1,
                        font: { family: 'Poppins', size: 11 },
                        color: '#94A3B8'
                    },
                    grid: {
                        color: 'rgba(226, 232, 240, 0.5)'
                    }
                },
                x: {
                    ticks: {
                        font: { family: 'Poppins', size: 11 },
                        color: '#94A3B8'
                    },
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}


/**
 * Render weekly trend line chart
 */
function renderWeeklyChart(canvas, data) {
    data = data.reverse();

    const labels = data.map(function (d) { return d.week; });
    const values = data.map(function (d) { return d.count; });

    new Chart(canvas, {
        type: 'line',
        data: {
            labels: labels.length > 0 ? labels : ['No data'],
            datasets: [{
                label: 'Weekly Falls',
                data: values.length > 0 ? values : [0],
                borderColor: '#0EA5E9',
                backgroundColor: 'rgba(14, 165, 233, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#0EA5E9',
                pointBorderColor: '#FFFFFF',
                pointBorderWidth: 2,
                pointRadius: 5,
                pointHoverRadius: 7
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    backgroundColor: '#1E293B',
                    titleFont: { family: 'Poppins', size: 12 },
                    bodyFont: { family: 'Poppins', size: 12 },
                    padding: 12,
                    cornerRadius: 8
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1,
                        font: { family: 'Poppins', size: 11 },
                        color: '#94A3B8'
                    },
                    grid: {
                        color: 'rgba(226, 232, 240, 0.5)'
                    }
                },
                x: {
                    ticks: {
                        font: { family: 'Poppins', size: 11 },
                        color: '#94A3B8'
                    },
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}


/**
 * Initialize edit user modals
 */
function initEditModals() {
    document.querySelectorAll('.edit-user-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const userId = this.dataset.id;
            const name = this.dataset.name;
            const email = this.dataset.email;
            const role = this.dataset.role;
            const contact1 = this.dataset.contact1;
            const contact2 = this.dataset.contact2;
            const contact3 = this.dataset.contact3;

            const form = document.getElementById('edit-user-form');
            if (form) {
                form.action = '/admin/users/' + userId + '/edit';
                document.getElementById('edit-name').value = name || '';
                document.getElementById('edit-email').value = email || '';
                document.getElementById('edit-role').value = role || 'caregiver';
                document.getElementById('edit-contact1').value = contact1 || '';
                document.getElementById('edit-contact2').value = contact2 || '';
                document.getElementById('edit-contact3').value = contact3 || '';
            }

            openModal('edit-user-modal');
        });
    });
}


/**
 * Initialize delete confirmation handlers
 */
function initDeleteConfirmations() {
    document.querySelectorAll('.delete-user-form').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            if (!confirm('Are you sure you want to delete this user? This action cannot be undone.')) {
                e.preventDefault();
            }
        });
    });
}
