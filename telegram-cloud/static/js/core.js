// Core utility functions

function formatBytes(bytes, decimals = 1) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

function formatDuration(seconds) {
    if (seconds < 60) return `${Math.round(seconds)}s`;
    if (seconds < 3600) return `${Math.round(seconds / 60)}m`;
    return `${Math.round(seconds / 3600)}h`;
}

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    const bgClass = type === 'success' ? 'bg-emerald-500/85' :
        type === 'error' ? 'bg-red-500/85' : 'bg-blue-500/85';

    toast.className = `fixed inset-x-4 bottom-28 sm:inset-x-auto sm:right-4 sm:bottom-6 px-5 py-3.5 rounded-2xl shadow-2xl text-white font-medium z-[60] backdrop-blur-xl border border-white/25 ${bgClass}`;
    toast.textContent = message;
    toast.style.animation = 'slideUp 0.3s ease-out';

    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(1rem)';
        toast.style.transition = 'all 0.3s';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// Auto-hide flash messages
document.addEventListener('DOMContentLoaded', () => {
    const flashMessages = document.getElementById('flash-messages');
    if (flashMessages) {
        setTimeout(() => {
            flashMessages.style.opacity = '0';
            flashMessages.style.transition = 'opacity 0.3s';
            setTimeout(() => flashMessages.remove(), 300);
        }, 5000);
    }
});
