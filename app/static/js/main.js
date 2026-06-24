// =============================================================================
// BALLOT BOX - Consolidated JavaScript Functionality
// =============================================================================

// =============================================================================
// INITIALIZATION
// =============================================================================
document.addEventListener('DOMContentLoaded', function() {
    // Initialize Bootstrap components
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(el) { return new bootstrap.Tooltip(el); });

    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function(el) { return new bootstrap.Popover(el); });

    // Initialize all modules
    initVotingPage();
    initForms();
    animatePageLoad();
    initScrollAnimations();
    animateProgressBars();
    loadThemePreference();
    initEnhancedFeatures();
    initScrollToTop();
    initCandidateInteractions();
    initFormValidation();
    initSearchFilter();
    initCountdownTimer();
    initNavbarScroll();
});

// =============================================================================
// CORE VOTING FUNCTIONALITY
// =============================================================================

function initVotingPage() {
    var candidateCards = document.querySelectorAll('.candidate-card');
    candidateCards.forEach(function(card) {
        card.addEventListener('click', function() {
            candidateCards.forEach(function(c) { c.classList.remove('selected'); });
            this.classList.add('selected');
            var candidateId = this.dataset && this.dataset.candidateId;
            if (candidateId) {
                var input = document.getElementById('selectedCandidate');
                if (input) input.value = candidateId;
            }
            var btn = document.getElementById('voteButton');
            if (btn) btn.disabled = false;
        });
    });
}

// Add missing selectCandidate function for vote.html
function selectCandidate(element, candidateId) {
    // Remove selected class from all cards
    document.querySelectorAll('.candidate-card').forEach(function(card) {
        card.classList.remove('selected');
    });
    
    // Add selected class to clicked card
    element.classList.add('selected');
    
    // Set the hidden input value
    var input = document.getElementById('selectedCandidate');
    if (input) {
        input.value = candidateId;
    }
    
    // Enable vote button
    var btn = document.getElementById('voteButton');
    if (btn) {
        btn.disabled = false;
    }
    
    // Visual feedback
    var cards = document.querySelectorAll('.candidate-card');
    cards.forEach(function(card) {
        card.style.transform = 'scale(1)';
        card.style.boxShadow = '';
    });
    element.style.transform = 'scale(1.05)';
    element.style.boxShadow = '0 10px 25px rgba(15, 118, 110, 0.3)';
}

function initForms() {
    document.querySelectorAll('.needs-validation').forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
}

function confirmAction(message) {
    return confirm(message || 'Are you sure you want to perform this action?');
}

// =============================================================================
// LOADING STATES & SKELETON SCREENS
// =============================================================================

class LoadingManager {
    constructor() {
        this.overlay = null;
        this.init();
    }

    init() {
        if (!document.querySelector('.loading-overlay')) {
            this.overlay = document.createElement('div');
            this.overlay.className = 'loading-overlay';
            this.overlay.innerHTML = '<div class="loading-spinner"></div>';
            document.body.appendChild(this.overlay);
        } else {
            this.overlay = document.querySelector('.loading-overlay');
        }
    }

    show() {
        this.overlay.classList.add('show');
    }

    hide() {
        this.overlay.classList.remove('show');
    }
}

class SkeletonLoader {
    static showSkeleton(container, type = 'card') {
        const skeletonHTML = this.getSkeletonTemplate(type);
        container.innerHTML = skeletonHTML;
    }

    static getSkeletonTemplate(type) {
        switch (type) {
            case 'card':
                return `
                    <div class="skeleton-container">
                        <div class="skeleton skeleton-text title"></div>
                        <div class="skeleton skeleton-text subtitle"></div>
                        <div class="skeleton skeleton-text"></div>
                        <div class="skeleton skeleton-text"></div>
                        <div class="skeleton skeleton-button"></div>
                    </div>
                `;
            case 'list':
                return `
                    <div class="skeleton-container">
                        ${Array(5).fill('').map(() => `
                            <div class="d-flex align-items-center mb-3">
                                <div class="skeleton skeleton-avatar me-3"></div>
                                <div class="flex-grow-1">
                                    <div class="skeleton skeleton-text"></div>
                                    <div class="skeleton skeleton-text" style="width: 60%;"></div>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                `;
            case 'form':
                return `
                    <div class="skeleton-container">
                        <div class="skeleton skeleton-text title mb-4"></div>
                        <div class="skeleton skeleton-text mb-3"></div>
                        <div class="skeleton skeleton-text mb-3"></div>
                        <div class="skeleton skeleton-text mb-3"></div>
                        <div class="skeleton skeleton-button"></div>
                    </div>
                `;
            default:
                return '<div class="skeleton skeleton-card"></div>';
        }
    }

    static hideSkeleton(container, content) {
        container.innerHTML = content;
        container.classList.add('fade-in');
    }
}

function showLoading(message) {
    message = message || 'Loading...';
    var overlay = document.getElementById('loading-overlay');
    if (!overlay) {
        overlay = document.createElement('div');
        overlay.id = 'loading-overlay';
        overlay.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.4);display:flex;justify-content:center;align-items:center;z-index:9999;color:#FAFAFA;font-size:0.9375rem;font-family:var(--font-body);';
        overlay.innerHTML = '<div class="text-center"><div class="spinner-border" style="width:2rem;height:2rem;border-width:2px;"></div><p class="mt-3 mb-0">' + message + '</p></div>';
        document.body.appendChild(overlay);
    }
}

function hideLoading() {
    var overlay = document.getElementById('loading-overlay');
    if (overlay) overlay.remove();
}

// =============================================================================
// ENHANCED FORM VALIDATION
// =============================================================================

class FormValidator {
    constructor(form) {
        this.form = form;
        this.fields = {};
        this.init();
    }

    init() {
        var inputs = this.form.querySelectorAll('input, textarea, select');
        inputs.forEach(input => this.addFieldValidation(input));
    }

    addFieldValidation(input) {
        var fieldName = input.name || input.id;
        this.fields[fieldName] = input;

        // Create feedback element
        var feedback = document.createElement('div');
        feedback.className = 'validation-feedback';
        feedback.id = `${fieldName}-feedback`;
        input.parentNode.appendChild(feedback);

        // Add validation events
        input.addEventListener('blur', () => this.validateField(input));
        input.addEventListener('input', () => this.validateField(input));
    }

    validateField(input) {
        var fieldName = input.name || input.id;
        var feedback = document.getElementById(`${fieldName}-feedback`);
        var isValid = true;
        let message = '';

        // Remove previous states
        input.classList.remove('valid', 'invalid');
        feedback.classList.remove('valid', 'invalid', 'show');

        // Required field validation
        if (input.required && !input.value.trim()) {
            isValid = false;
            message = 'This field is required';
        }

        // Email validation
        if (input.type === 'email' && input.value) {
            var emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(input.value)) {
                isValid = false;
                message = 'Please enter a valid email address';
            }
        }

        // Password strength validation
        if (input.type === 'password' && input.value) {
            var strength = this.checkPasswordStrength(input.value);
            this.updatePasswordStrength(input, strength);
        }

        // Update UI based on validation
        if (input.value) {
            if (isValid) {
                input.classList.add('valid');
                feedback.className = 'validation-feedback valid show';
                feedback.innerHTML = '<i class="bi bi-check-circle-fill"></i>Valid';
            } else {
                input.classList.add('invalid');
                feedback.className = 'validation-feedback invalid show';
                feedback.innerHTML = `<i class="bi bi-exclamation-circle-fill"></i>${message}`;
            }
        }
    }

    checkPasswordStrength(password) {
        let strength = 0;
        if (password.length >= 8) strength++;
        if (/[a-z]/.test(password)) strength++;
        if (/[A-Z]/.test(password)) strength++;
        if (/[0-9]/.test(password)) strength++;
        if (/[^a-zA-Z0-9]/.test(password)) strength++;

        if (strength <= 2) return { strength: 'weak', score: strength };
        if (strength <= 4) return { strength: 'medium', score: strength };
        return { strength: 'strong', score: strength };
    }

    updatePasswordStrength(input, strength) {
        var strengthBar = input.parentNode.querySelector('.password-strength');
        var strengthText = input.parentNode.querySelector('.password-strength-text');

        if (!strengthBar) {
            strengthBar = document.createElement('div');
            strengthBar.className = 'password-strength';
            input.parentNode.appendChild(strengthBar);

            strengthText = document.createElement('div');
            strengthText.className = 'password-strength-text';
            input.parentNode.appendChild(strengthText);
        }

        strengthBar.className = `password-strength ${strength.strength}`;
        strengthText.textContent = `Password strength: ${strength.strength}`;
        strengthText.style.color = strength.strength === 'weak' ? '#ef4444' : 
                                  strength.strength === 'medium' ? '#f59e0b' : '#10b981';
    }
}

// =============================================================================
// ANIMATIONS & VISUAL EFFECTS
// =============================================================================

function animatePageLoad() {
    var elements = document.querySelectorAll('.card, .gov-card, .hero-title, .display-4');
    elements.forEach(function(el, index) {
        el.style.opacity = '0';
        setTimeout(function() {
            el.style.transition = 'opacity 0.35s ease';
            el.style.opacity = '1';
        }, index * 50);
    });
}

function initScrollAnimations() {
    var observer = new IntersectionObserver(function(entries) {
        entries.forEach(function(entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add('fade-in-up');
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.05, rootMargin: '0px 0px -20px 0px' });
    document.querySelectorAll('.card, .stat-card, .gov-card').forEach(function(el) {
        observer.observe(el);
    });
}

function animateProgressBars() {
    document.querySelectorAll('.progress-bar, .vote-progress-bar').forEach(function(bar) {
        var w = bar.getAttribute('data-width') || bar.getAttribute('aria-valuenow');
        if (w) {
            bar.style.width = '0%';
            setTimeout(function() {
                bar.style.width = w + '%';
                bar.style.transition = 'width 0.8s ease-out';
            }, 100);
        }
    });
}

function animateResults() {
    var resultsContainer = document.querySelector('.results-container');
    if (resultsContainer) {
        resultsContainer.style.opacity = '0';
        setTimeout(function() {
            resultsContainer.style.transition = 'opacity 0.6s ease';
            resultsContainer.style.opacity = '1';
        }, 200);
    }
}

// =============================================================================
// THEME MANAGEMENT
// =============================================================================

function toggleDarkMode() {
    var body = document.body;
    var themeToggle = document.querySelector('.theme-toggle');
    if (body.classList.contains('dark-mode')) {
        body.classList.remove('dark-mode');
        if (themeToggle) {
            themeToggle.classList.remove('dark-mode');
            themeToggle.classList.add('light-mode');
            var span = themeToggle.querySelector('.theme-toggle-label, span');
            if (span) span.textContent = 'Dark';
        }
        localStorage.setItem('theme', 'light');
    } else {
        body.classList.add('dark-mode');
        if (themeToggle) {
            themeToggle.classList.remove('light-mode');
            themeToggle.classList.add('dark-mode');
            var span = themeToggle.querySelector('.theme-toggle-label, span');
            if (span) span.textContent = 'Light';
        }
        localStorage.setItem('theme', 'dark');
    }
}

function loadThemePreference() {
    var saved = localStorage.getItem('theme');
    var themeToggle = document.querySelector('.theme-toggle');
    if (saved === 'dark') {
        document.body.classList.add('dark-mode');
        if (themeToggle) {
            themeToggle.classList.remove('light-mode');
            themeToggle.classList.add('dark-mode');
            var span = themeToggle.querySelector('.theme-toggle-label, span');
            if (span) span.textContent = 'Light';
        }
    }
}

// =============================================================================
// SCROLL FUNCTIONALITY
// =============================================================================

function initScrollToTop() {
    var fab = document.querySelector('.fab');
    if (fab) {
        fab.classList.add('fab-hidden');
        window.addEventListener('scroll', function() {
            if (window.pageYOffset > 300) {
                fab.classList.remove('fab-hidden');
                fab.style.display = 'flex';
            } else {
                fab.classList.add('fab-hidden');
                fab.style.display = 'none';
            }
        });
    }
}

function scrollToTop() {
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// =============================================================================
// ENHANCED VOTING FEATURES
// =============================================================================

function initEnhancedFeatures() {
    // Initialize live vote updates
    setInterval(updateLiveVotes, 5000);
    
    // Initialize export functions
    initExportFunctions();
    
    // Initialize progress indicators
    initProgressIndicators();
}

function initCandidateInteractions() {
    var candidateCards = document.querySelectorAll('.candidate-card');
    candidateCards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-10px) scale(1.02)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
    });
}

function validateVoteForm() {
    var selectedCandidates = document.querySelectorAll('input[name="candidate"]:checked');
    var positions = document.querySelectorAll('.position-group');
    var isValid = true;
    
    // Check if at least one candidate is selected
    if (selectedCandidates.length === 0) {
        showError('Please select at least one candidate');
        isValid = false;
    }
    
    // Check each position has a selection
    positions.forEach(position => {
        var positionCandidates = position.querySelectorAll('input[name="candidate"]:checked');
        if (positionCandidates.length === 0) {
            showError('Please select a candidate for ' + position.querySelector('h3').textContent);
            isValid = false;
        }
    });
    
    return isValid;
}

function showError(message) {
    var errorDiv = document.querySelector('.vote-error');
    if (!errorDiv) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'vote-error alert alert-danger';
        var voteForm = document.querySelector('form');
        if (voteForm) voteForm.insertBefore(errorDiv, voteForm.firstChild);
    }
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';
    
    setTimeout(function() {
        errorDiv.style.display = 'none';
    }, 5000);
}

// =============================================================================
// SEARCH & FILTER FUNCTIONALITY
// =============================================================================

function initSearchFilter() {
    var searchInput = document.querySelector('#candidate-search');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            filterCandidates(this.value);
        });
    }
}

function filterCandidates(searchTerm) {
    var candidateCards = document.querySelectorAll('.candidate-card');
    var term = searchTerm.toLowerCase();
    
    candidateCards.forEach(card => {
        var name = card.querySelector('.candidate-name').textContent.toLowerCase();
        var party = card.querySelector('.candidate-party').textContent.toLowerCase();
        
        if (name.includes(term) || party.includes(term)) {
            card.style.display = 'block';
        } else {
            card.style.display = 'none';
        }
    });
}

// =============================================================================
// COUNTDOWN TIMER
// =============================================================================

function initCountdownTimer() {
    var endDateElement = document.querySelector('#election-end-date');
    if (endDateElement) {
        var endDate = new Date(endDateElement.textContent);
        startElectionCountdown(endDate);
    }
}

function startElectionCountdown(endDate) {
    var timerElement = document.querySelector('#election-timer');
    
    if (!timerElement) return;
    
    function updateTimer() {
        var now = new Date().getTime();
        var distance = endDate - now;
        
        if (distance < 0) {
            timerElement.innerHTML = 'Election Ended';
            return;
        }
        
        var days = Math.floor(distance / (1000 * 60 * 60 * 24));
        var hours = Math.floor((distance % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
        var minutes = Math.floor((distance % (1000 * 60 * 60)) / (1000 * 60));
        var seconds = Math.floor((distance % (1000 * 60)) / 1000);
        
        timerElement.innerHTML = days + 'd ' + hours + 'h ' + minutes + 'm ' + seconds + 's';
    }
    
    updateTimer();
    setInterval(updateTimer, 1000);
}

// =============================================================================
// LIVE VOTE COUNT UPDATES
// =============================================================================

function updateLiveVotes() {
    var voteElements = document.querySelectorAll('.vote-count');
    
    voteElements.forEach(element => {
        var currentVotes = parseInt(element.textContent);
        var increment = Math.floor(Math.random() * 3) + 1;
        var newVotes = currentVotes + increment;
        
        // Animate the number change
        animateNumber(element, currentVotes, newVotes);
    });
}

function animateNumber(element, start, end) {
    var duration = 1000;
    var startTime = performance.now();
    
    function updateNumber(currentTime) {
        var elapsed = currentTime - startTime;
        var progress = Math.min(elapsed / duration, 1);
        var current = Math.floor(start + (end - start) * progress);
        
        element.textContent = current;
        
        if (progress < 1) {
            requestAnimationFrame(updateNumber);
        }
    }
    
    requestAnimationFrame(updateNumber);
}

// =============================================================================
// EXPORT FUNCTIONS
// =============================================================================

function initExportFunctions() {
    // Add click handlers for export buttons
    var pdfBtn = document.querySelector('#export-pdf');
    var excelBtn = document.querySelector('#export-excel');
    
    if (pdfBtn) pdfBtn.addEventListener('click', exportToPDF);
    if (excelBtn) excelBtn.addEventListener('click', exportToExcel);
}

function exportToPDF() {
    var btn = event.target;
    var originalText = btn.innerHTML;
    
    btn.disabled = true;
    btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Generating...';
    
    setTimeout(function() {
        btn.disabled = false;
        btn.innerHTML = originalText;
        alert('PDF export functionality would be implemented here');
    }, 2000);
}

function exportToExcel() {
    var btn = event.target;
    var originalText = btn.innerHTML;
    
    btn.disabled = true;
    btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Generating...';
    
    setTimeout(function() {
        btn.disabled = false;
        btn.innerHTML = originalText;
        alert('Excel export functionality would be implemented here');
    }, 2000);
}

// =============================================================================
// PROGRESS INDICATORS
// =============================================================================

function initProgressIndicators() {
    // Initialize circular progress indicators
    var circularProgressElements = document.querySelectorAll('.circular-progress-container');
    circularProgressElements.forEach(container => {
        var percentage = parseInt(container.dataset.percentage) || 0;
        new CircularProgress(container, percentage);
    });
}

class ProgressIndicator {
    constructor() {
        this.currentStep = 1;
        this.totalSteps = 3;
    }

    createStepProgress() {
        var progressHTML = `
            <div class="step-progress">
                ${Array(this.totalSteps).fill('').map((_, index) => `
                    <div class="step ${index === 0 ? 'active' : ''}" data-step="${index + 1}">
                        <div class="step-circle">${index + 1}</div>
                        <div class="step-label">${this.getStepLabel(index + 1)}</div>
                    </div>
                `).join('')}
            </div>
        `;
        return progressHTML;
    }

    getStepLabel(step) {
        var labels = ['Select Candidates', 'Review & Confirm', 'Submit Vote'];
        return labels[step - 1] || `Step ${step}`;
    }

    updateProgress(currentStep) {
        this.currentStep = currentStep;
        
        document.querySelectorAll('.step').forEach((step, index) => {
            var stepNum = index + 1;
            step.classList.remove('active', 'completed');
            
            if (stepNum === currentStep) {
                step.classList.add('active');
            } else if (stepNum < currentStep) {
                step.classList.add('completed');
                step.querySelector('.step-circle').innerHTML = '<i class="bi bi-check"></i>';
            } else {
                step.querySelector('.step-circle').innerHTML = stepNum;
            }
        });
    }
}

class CircularProgress {
    constructor(container, percentage = 0) {
        this.container = container;
        this.percentage = percentage;
        this.init();
    }

    init() {
        var circumference = 2 * Math.PI * 45;
        var offset = circumference - (this.percentage / 100) * circumference;

        this.container.innerHTML = `
            <div class="circular-progress">
                <svg width="120" height="120">
                    <circle class="circular-progress-circle circular-progress-bg" 
                            cx="60" cy="60" r="45"></circle>
                    <circle class="circular-progress-circle circular-progress-fill" 
                            cx="60" cy="60" r="45"
                            stroke-dasharray="${circumference}"
                            stroke-dashoffset="${offset}"></circle>
                </svg>
                <div class="circular-progress-text">${this.percentage}%</div>
            </div>
        `;
    }

    updatePercentage(newPercentage) {
        this.percentage = newPercentage;
        this.init();
    }
}

// =============================================================================
// FORM VALIDATION INITIALIZATION
// =============================================================================

function initFormValidation() {
    var forms = document.querySelectorAll('.enhanced-form');
    forms.forEach(form => new FormValidator(form));
}

// =============================================================================
// SMOOTH SCROLLING FOR ANCHOR LINKS
// =============================================================================

document.querySelectorAll('a[href^="#"]').forEach(function(anchor) {
    anchor.addEventListener('click', function(e) {
        var href = this.getAttribute('href');
        if (href === '#') return;
        var target = document.querySelector(href);
        if (target) {
            e.preventDefault();
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    });
});

// =============================================================================
// NAVBAR SCROLL EFFECT
// =============================================================================

function initNavbarScroll() {
    var navbar = document.querySelector('.navbar-glass');
    if (!navbar) return;
    
    window.addEventListener('scroll', function() {
        if (window.scrollY > 50) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    });
}

// =============================================================================
// GLOBAL UTILITIES
// =============================================================================

// Global loading manager instance
window.loadingManager = new LoadingManager();

// Global progress indicator instance
window.progressIndicator = new ProgressIndicator();

// Make functions globally available
window.toggleDarkMode = toggleDarkMode;
window.scrollToTop = scrollToTop;
window.showLoading = showLoading;
window.hideLoading = hideLoading;
window.confirmAction = confirmAction;
