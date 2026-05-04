/**
 * Fall Detection System — Caregiver Dashboard Charts
 * Uses Chart.js for personal fall analytics
 */

document.addEventListener('DOMContentLoaded', function () {
    initCaregiverCharts();
});


/**
 * Initialize Chart.js charts for caregiver dashboard
 */
function initCaregiverCharts() {
    const dailyCanvas = document.getElementById('dailyChart');
    const weeklyCanvas = document.getElementById('weeklyChart');

    if (!dailyCanvas && !weeklyCanvas) return;

    // Fetch personal stats from API
    fetch('/caregiver/api/stats')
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
 * Render personal falls per day bar chart
 */
function renderDailyChart(canvas, data) {
    data = data.reverse();

    const labels = data.map(function (d) {
        var parts = d.day.split('-');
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
                backgroundColor: 'rgba(14, 165, 233, 0.7)',
                borderColor: 'rgba(14, 165, 233, 1)',
                borderWidth: 1,
                borderRadius: 6,
                barThickness: 32
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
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
                    grid: { color: 'rgba(226, 232, 240, 0.5)' }
                },
                x: {
                    ticks: {
                        font: { family: 'Poppins', size: 11 },
                        color: '#94A3B8'
                    },
                    grid: { display: false }
                }
            }
        }
    });
}


/**
 * Render personal weekly trend line chart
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
                borderColor: '#3B82F6',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#3B82F6',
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
                legend: { display: false },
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
                    grid: { color: 'rgba(226, 232, 240, 0.5)' }
                },
                x: {
                    ticks: {
                        font: { family: 'Poppins', size: 11 },
                        color: '#94A3B8'
                    },
                    grid: { display: false }
                }
            }
        }
    });
}
