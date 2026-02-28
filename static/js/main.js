/* ==========================================
   TRENDY THREADS - MAIN JAVASCRIPT
   ========================================== */

// ── Navbar scroll effect ──
window.addEventListener('scroll', function () {
    const navbar = document.getElementById('mainNavbar');
    if (navbar) {
        if (window.scrollY > 50) navbar.classList.add('scrolled');
        else navbar.classList.remove('scrolled');
    }
});

// ── Auto-dismiss alerts after 4 seconds ──
document.addEventListener('DOMContentLoaded', function () {
    setTimeout(function () {
        document.querySelectorAll('.alert.alert-dismissible').forEach(function (alert) {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        });
    }, 4000);
});

// ── Back to top ──
window.addEventListener('scroll', function () {
    const btn = document.getElementById('backToTop');
    if (btn) {
        btn.style.display = window.scrollY > 300 ? 'flex' : 'none';
    }
});

// ── Toast notifications ──
function showToast(message, type) {
    type = type || 'success';
    const container = document.getElementById('toastContainer') || createToastContainer();
    const id = 'toast-' + Date.now();
    container.innerHTML += `
        <div id="${id}" class="toast align-items-center text-bg-${type} border-0 show" role="alert">
            <div class="d-flex">
                <div class="toast-body">${message}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>`;
    setTimeout(() => {
        const t = document.getElementById(id);
        if (t) t.remove();
    }, 3500);
}

function createToastContainer() {
    const el = document.createElement('div');
    el.id = 'toastContainer';
    el.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    el.style.zIndex = 9999;
    document.body.appendChild(el);
    return el;
}
