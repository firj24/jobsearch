// static/js/script.js

// Inisialisasi AOS
AOS.init();

// Scroll-to-Top Button Functionality
const scrollToTopBtn = document.getElementById('scrollToTopBtn');

window.addEventListener('scroll', () => {
    if (window.pageYOffset > 300) {
        scrollToTopBtn.style.display = 'block';
    } else {
        scrollToTopBtn.style.display = 'none';
    }
});

scrollToTopBtn.addEventListener('click', () => {
    window.scrollTo({
        top: 0,
        behavior: 'smooth'
    });
});

// Autocomplete Functionality
const searchInput = document.getElementById('search-input');
const autocompleteList = document.getElementById('autocomplete-list');

if (searchInput) {
    searchInput.addEventListener('input', function() {
        const query = this.value;

        if (query.length < 3) {
            autocompleteList.innerHTML = '';
            return;
        }

        fetch(`/autocomplete?q=${encodeURIComponent(query)}`)
            .then(response => response.json())
            .then(suggestions => {
                autocompleteList.innerHTML = '';
                suggestions.forEach(suggestion => {
                    const div = document.createElement('div');
                    div.classList.add('autocomplete-item');
                    div.textContent = suggestion;
                    div.addEventListener('click', function() {
                        searchInput.value = this.textContent;
                        autocompleteList.innerHTML = '';
                    });
                    autocompleteList.appendChild(div);
                });
            })
            .catch(error => {
                console.error('Error fetching autocomplete suggestions:', error);
            });
    });
}

// View Details Modal Functionality
document.addEventListener('DOMContentLoaded', function() {
    const viewDetailButtons = document.querySelectorAll('.view-details-btn');
    const jobDetailModal = new bootstrap.Modal(document.getElementById('jobDetailModal'));

    viewDetailButtons.forEach(button => {
        button.addEventListener('click', function(event) {
            event.preventDefault();
            const jobId = this.getAttribute('data-job-id');

            fetch(`/job_detail/${jobId}`)
                .then(response => response.json())
                .then(data => {
                    if (data.error) {
                        alert(data.error);
                        return;
                    }
                    document.getElementById('modal-job-title').textContent = data.job_title;
                    document.getElementById('modal-company').textContent = data.company;
                    document.getElementById('modal-location').textContent = data.location;
                    document.getElementById('modal-category').textContent = data.category;
                    document.getElementById('modal-subcategory').textContent = data.subcategory || 'N/A';
                    document.getElementById('modal-type').textContent = data.type || 'N/A';
                    document.getElementById('modal-descriptions').textContent = data.descriptions;

                    jobDetailModal.show();
                })
                .catch(error => {
                    console.error('Error fetching job details:', error);
                });
        });
    });
});

// Pagination Functionality
document.addEventListener('DOMContentLoaded', function() {
    const jobsContainer = document.getElementById('jobs-container');
    const pagination = document.getElementById('pagination');
    const selectedCategory = jobsContainer ? jobsContainer.getAttribute('data-category') : '';

    function loadJobs(page = 1) {
        fetch(`/load_jobs?page=${page}&category=${encodeURIComponent(selectedCategory)}`)
            .then(response => response.json())
            .then(data => {
                // Render jobs
                if (jobsContainer) {
                    jobsContainer.innerHTML = '';
                    data.jobs.forEach(job => {
                        const jobCard = `
                            <div class="col" data-aos="fade-up">
                                <div class="card h-100">
                                    <div class="card-body">
                                        <h5 class="card-title">${job.job_title}</h5>
                                        <p class="card-text"><strong>Company:</strong> ${job.company}</p>
                                    </div>
                                    <div class="card-footer">
                                        <a href="#" class="btn btn-primary view-details-btn" data-job-id="${job.index}"><i class="bi bi-info-circle me-2"></i> View Details</a>
                                    </div>
                                </div>
                            </div>
                        `;
                        jobsContainer.insertAdjacentHTML('beforeend', jobCard);
                    });
                }

                // Render pagination
                if (pagination) {
                    pagination.innerHTML = '';
                    for (let i = 1; i <= data.total_pages; i++) {
                        const pageItem = `
                            <li class="page-item ${i === data.current_page ? 'active' : ''}">
                                <a class="page-link" href="#" data-page="${i}">${i}</a>
                            </li>
                        `;
                        pagination.insertAdjacentHTML('beforeend', pageItem);
                    }
                }

                // Re-initialize AOS
                AOS.refresh();

                // Re-attach event listeners for "View Details" buttons
                attachViewDetailListeners();
            })
            .catch(error => {
                console.error('Error loading jobs:', error);
            });
    }

    function attachViewDetailListeners() {
        const viewDetailButtons = document.querySelectorAll('.view-details-btn');
        const jobDetailModal = new bootstrap.Modal(document.getElementById('jobDetailModal'));

        viewDetailButtons.forEach(button => {
            button.addEventListener('click', function(event) {
                event.preventDefault();
                const jobId = this.getAttribute('data-job-id');

                fetch(`/job_detail/${jobId}`)
                    .then(response => response.json())
                    .then(data => {
                        if (data.error) {
                            alert(data.error);
                            return;
                        }
                        document.getElementById('modal-job-title').textContent = data.job_title;
                        document.getElementById('modal-company').textContent = data.company;
                        document.getElementById('modal-location').textContent = data.location;
                        document.getElementById('modal-category').textContent = data.category;
                        document.getElementById('modal-subcategory').textContent = data.subcategory || 'N/A';
                        document.getElementById('modal-type').textContent = data.type || 'N/A';
                        document.getElementById('modal-descriptions').textContent = data.descriptions;

                        jobDetailModal.show();
                    })
                    .catch(error => {
                        console.error('Error fetching job details:', error);
                    });
            });
        });
    }

    // Initial load
    loadJobs();

    // Handle pagination click
    if (pagination) {
        pagination.addEventListener('click', function(event) {
            event.preventDefault();
            if (event.target.tagName === 'A') {
                const page = parseInt(event.target.getAttribute('data-page'));
                if (!isNaN(page)) {
                    loadJobs(page);
                }
            }
        });
    }
});

// Dark Mode Toggle Functionality
const darkModeToggle = document.getElementById('darkModeToggle');
const htmlElement = document.documentElement;

// Cek preferensi mode dari localStorage
if (localStorage.getItem('theme') === 'dark') {
    htmlElement.setAttribute('data-theme', 'dark');
    darkModeToggle.checked = true;
} else {
    htmlElement.setAttribute('data-theme', 'light');
    darkModeToggle.checked = false;
}

darkModeToggle.addEventListener('change', function() {
    if (this.checked) {
        htmlElement.setAttribute('data-theme', 'dark');
        localStorage.setItem('theme', 'dark');
    } else {
        htmlElement.setAttribute('data-theme', 'light');
        localStorage.setItem('theme', 'light');
    }
});
