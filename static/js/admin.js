/* ==========================================
   TRENDY THREADS - ADMIN JAVASCRIPT
   ========================================== */

document.addEventListener('DOMContentLoaded', function () {
    // ── Sidebar toggle ──
    const toggleBtn = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('adminSidebar');
    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', function () {
            sidebar.classList.toggle('show');
        });
    }

    // ── Auto-dismiss alerts ──
    setTimeout(function () {
        document.querySelectorAll('.alert-dismissible').forEach(function (el) {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(el);
            if (bsAlert) bsAlert.close();
        });
    }, 4000);

    // ── Confirm deletions via data attribute ──
    document.querySelectorAll('[data-confirm]').forEach(function (el) {
        el.addEventListener('click', function (e) {
            if (!confirm(this.dataset.confirm)) e.preventDefault();
        });
    });
});
