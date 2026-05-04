/**
 * Fall Detection System — Main JavaScript
 * Global utilities, flash message handling, sidebar toggle
 */

document.addEventListener('DOMContentLoaded', function () {
    // ── Flash Messages Auto-dismiss ──
    initFlashMessages();

    // ── Sidebar Toggle (Mobile) ──
    initSidebarToggle();

    // ── Navbar Scroll Effect ──
    initNavbarScroll();
});


/**
 * Auto-dismiss flash messages after 5 seconds
 */
function initFlashMessages() {
    const flashMessages = document.querySelectorAll('.flash-message');
    flashMessages.forEach(function (msg) {
        // Auto dismiss after 5 seconds
        setTimeout(function () {
            msg.style.animation = 'slideOut 0.3s ease forwards';
            setTimeout(function () { msg.remove(); }, 300);
        }, 5000);

        // Manual close button
        const closeBtn = msg.querySelector('.close-flash');
        if (closeBtn) {
            closeBtn.addEventListener('click', function () {
                msg.style.animation = 'slideOut 0.3s ease forwards';
                setTimeout(function () { msg.remove(); }, 300);
            });
        }
    });

    // Add slideOut animation
    if (!document.querySelector('#flash-anim-style')) {
        const style = document.createElement('style');
        style.id = 'flash-anim-style';
        style.textContent = `
            @keyframes slideOut {
                from { opacity: 1; transform: translateX(0); }
                to { opacity: 0; transform: translateX(100%); }
            }
        `;
        document.head.appendChild(style);
    }
}


/**
 * Sidebar toggle for mobile responsive layout
 */
function initSidebarToggle() {
    const toggle = document.querySelector('.sidebar-toggle');
    const sidebar = document.querySelector('.sidebar');
    const overlay = document.querySelector('.sidebar-overlay');

    if (toggle && sidebar) {
        toggle.addEventListener('click', function () {
            sidebar.classList.toggle('open');
            if (overlay) overlay.classList.toggle('active');
        });

        if (overlay) {
            overlay.addEventListener('click', function () {
                sidebar.classList.remove('open');
                overlay.classList.remove('active');
            });
        }
    }
}


/**
 * Navbar scroll shadow effect
 */
function initNavbarScroll() {
    const navbar = document.querySelector('.navbar');
    if (navbar) {
        window.addEventListener('scroll', function () {
            if (window.scrollY > 10) {
                navbar.classList.add('scrolled');
            } else {
                navbar.classList.remove('scrolled');
            }
        });
    }
}


/**
 * Confirm action before proceeding (for delete actions)
 */
function confirmAction(message) {
    return confirm(message || 'Are you sure you want to proceed?');
}


/**
 * Open a modal by ID
 */
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}


/**
 * Close a modal by ID
 */
function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }
}


/**
 * Format a date string to a nice readable format
 */
function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}
