// Initialize dashboard chart when page loads
document.addEventListener('DOMContentLoaded', function () {
    const chartCanvas = document.getElementById('statusChart');
    if (chartCanvas) {
        const pending = parseInt(chartCanvas.getAttribute('data-pending')) || 0;
        const progress = parseInt(chartCanvas.getAttribute('data-progress')) || 0;
        const completed = parseInt(chartCanvas.getAttribute('data-completed')) || 0;

        new Chart(chartCanvas, {
            type: 'doughnut',
            data: {
                labels: ['Pending', 'In Progress', 'Completed'],
                datasets: [{
                    data: [pending, progress, completed],
                    backgroundColor: [
                        '#ffc107', // yellow/warning
                        '#0d6efd', // blue/primary
                        '#198754'  // green/success
                    ],
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            boxWidth: 12,
                            padding: 15
                        }
                    }
                },
                cutout: '70%'
            }
        });
    }
});
