document.addEventListener('DOMContentLoaded', async () => {
    const ok = await window.requireAuth();
    if (!ok) return;

    const tabs = document.querySelectorAll('.tab');
    const contents = document.querySelectorAll('.content');
    const labourForm = document.getElementById('labourForm');
    const postedJobsContainer = document.getElementById('postedJobs');
    const jobAlertsContainer = document.getElementById('dynamicJobAlerts');
    const noJobsMessage = document.getElementById('noJobsMessage');

    let savedJobs = [];
    await loadJobs();

    // Tab Switching
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            contents.forEach(c => c.classList.remove('active'));

            tab.classList.add('active');
            const target = tab.dataset.tab;
            document.getElementById(target).classList.add('active');

            if (target === 'alerts') {
                fetchNewsUpdates();
            }
        });
    });

    // Form Submission
    labourForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const job = {
            workType: document.getElementById('workType').value,
            peopleCount: document.getElementById('peopleCount').value,
            date: document.getElementById('date').value,
            duration: document.getElementById('duration').value,
            village: document.getElementById('village').value,
            location: document.getElementById('location').value,
            address: document.getElementById('address').value,
            wage: document.getElementById('wage').value,
            contact: document.getElementById('contact').value,
            additionalInfo: document.getElementById('additionalInfo').value
        };

        try {
            await createJob(job);
            labourForm.reset();
            await loadJobs();
            showToast('Requirement posted successfully!');
        } catch (err) {
            console.error(err);
            alert(err?.message || 'Failed to post requirement');
        }
    });

    async function loadJobs() {
        try {
            const resp = await fetch('/api/labour/jobs', { credentials: 'same-origin' });
            const data = await resp.json().catch(() => ({}));
            if (!resp.ok) throw new Error(data.message || 'Failed to load jobs');
            savedJobs = Array.isArray(data.items) ? data.items : [];
            updateJobsDisplay();
        } catch (err) {
            savedJobs = [];
            updateJobsDisplay();
            console.warn('Failed to load labour jobs:', err);
        }
    }

    async function createJob(payload) {
        const resp = await fetch('/api/labour/jobs', {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) throw new Error(data.message || 'Failed to post requirement');
        return data.item;
    }

    async function removeJob(id) {
        const resp = await fetch(`/api/labour/jobs/${encodeURIComponent(id)}`, {
            method: 'DELETE',
            credentials: 'same-origin'
        });
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) throw new Error(data.message || 'Failed to delete job');
    }

    function updateJobsDisplay() {
        postedJobsContainer.innerHTML = '';
        jobAlertsContainer.innerHTML = '';

        if (savedJobs.length === 0) {
            noJobsMessage.style.display = 'block';
            return;
        }

        noJobsMessage.style.display = 'none';
        savedJobs.forEach(job => renderJob(job));
    }

    function renderJob(job) {
        const jobCard = document.createElement('div');
        jobCard.className = 'posted-job';
        jobCard.innerHTML = `
            <h4>${job.workType}</h4>
            <p><i class="fas fa-users"></i> ${job.peopleCount} workers</p>
            <p><i class="fas fa-calendar"></i> ${job.date} (${job.duration} days)</p>
            <p><i class="fas fa-map-marker-alt"></i> ${job.village}, ${job.location}</p>
            <p><i class="fas fa-rupee-sign"></i> ₹${job.wage}/day</p>
            <p><i class="fas fa-phone"></i> ${job.contact}</p>
            ${job._id ? `<button class="delete-btn" onclick="deleteJob('${job._id}')">Remove</button>` : ''}
        `;
        postedJobsContainer.appendChild(jobCard);

        const alertCard = document.createElement('div');
        alertCard.className = 'alert-card';
        alertCard.innerHTML = `
            <h4>Labour Need: ${job.workType}</h4>
            <p>${job.peopleCount} workers needed at ${job.village} starting ${job.date}. Wage: ₹${job.wage}/day.</p>
        `;
        jobAlertsContainer.appendChild(alertCard);
    }

    window.deleteJob = async (id) => {
        try {
            await removeJob(id);
            await loadJobs();
            showToast('Job removed');
        } catch (err) {
            console.error(err);
            alert(err?.message || 'Failed to remove job');
        }
    };

    function fetchNewsUpdates() {
        const newsList = document.getElementById('newsList');
        newsList.innerHTML = '<div class="loading-spinner"><i class="fas fa-spinner fa-spin"></i><p>Loading news...</p></div>';

        fetch('/news')
            .then(res => res.json())
            .then(data => {
                newsList.innerHTML = '';
                if (data && data.results) {
                    data.results.forEach(article => {
                        const card = document.createElement('div');
                        card.className = 'alert-card';
                        card.innerHTML = `
                            <h4>${article.title}</h4>
                            <p>${article.description || ''}</p>
                            <a href="${article.link}" target="_blank" class="news-link">Read more <i class="fas fa-external-link-alt"></i></a>
                        `;
                        newsList.appendChild(card);
                    });
                } else {
                    newsList.innerHTML = '<p>No news updates available at the moment.</p>';
                }
            })
            .catch(err => {
                console.error(err);
                newsList.innerHTML = '<p>Error loading news. Please try again later.</p>';
            });
    }

    function showToast(msg) {
        const container = document.getElementById('toastContainer');
        const toast = document.createElement('div');
        toast.className = 'toast';
        toast.innerHTML = `<i class="fas fa-check-circle"></i> <span>${msg}</span>`;
        container.appendChild(toast);
        setTimeout(() => toast.remove(), 3000);
    }

    // Initialize News on load if alerts tab is active
    if (document.querySelector('.tab[data-tab="alerts"]').classList.contains('active')) {
        fetchNewsUpdates();
    }
});
